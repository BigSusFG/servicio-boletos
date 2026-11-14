from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR))).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE = DATA_DIR / os.getenv("STATE_FILE_NAME", "boletos.json")
DEFAULT_TICKETS = int(os.getenv("NUM_BOLETOS", "5"))
RESERVATION_SECONDS = int(os.getenv("RESERVA_SEGUNDOS", "30"))

app = FastAPI(
    title="Servicio Web de Boletos",
    version="1.0.0",
    description="API REST para consultar, apartar, comprar y cancelar boletos de forma concurrente.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

_lock = threading.Lock()
boletos: Dict[str, dict] = {}


class Configuracion(BaseModel):
    cantidad: int = Field(ge=1, le=200)


class Reserva(BaseModel):
    cliente: str = Field(min_length=1, max_length=50)
    boleto: str = Field(min_length=2, max_length=10)


class Compra(BaseModel):
    cliente: str = Field(min_length=1, max_length=50)
    boleto: str = Field(min_length=2, max_length=10)


def ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


def normalizar_boleto(valor: str) -> str:
    return valor.strip().upper()


def guardar_estado() -> None:
    STATE_FILE.write_text(
        json.dumps(boletos, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def crear_boletos(cantidad: int) -> None:
    boletos.clear()
    for i in range(1, cantidad + 1):
        boletos[f"B{i}"] = {
            "estado": "DISPONIBLE",
            "cliente": None,
            "expira": None,
        }
    guardar_estado()


def cargar_estado() -> None:
    global boletos
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data:
                boletos = data
                return
        except (json.JSONDecodeError, OSError):
            pass
    crear_boletos(DEFAULT_TICKETS)


def limpiar_reservas_expiradas() -> None:
    cambiado = False
    ahora = ahora_utc()
    for info in boletos.values():
        if info["estado"] != "APARTADO" or not info.get("expira"):
            continue
        try:
            expira = datetime.fromisoformat(info["expira"])
        except ValueError:
            expira = ahora
        if expira <= ahora:
            info["estado"] = "DISPONIBLE"
            info["cliente"] = None
            info["expira"] = None
            cambiado = True
    if cambiado:
        guardar_estado()


def vista_boleto(boleto_id: str, info: dict) -> dict:
    return {
        "id": boleto_id,
        "estado": info["estado"],
        "cliente": info.get("cliente"),
        "expira": info.get("expira"),
    }


cargar_estado()


@app.get("/", response_class=HTMLResponse)
def inicio():
    return (BASE_DIR / "templates" / "index.html").read_text(encoding="utf-8")


@app.get("/api/boletos")
def listar_boletos():
    with _lock:
        limpiar_reservas_expiradas()
        return {
            "total": len(boletos),
            "reserva_segundos": RESERVATION_SECONDS,
            "boletos": [vista_boleto(k, v) for k, v in boletos.items()],
        }


@app.get("/api/boletos/{boleto_id}")
def obtener_boleto(boleto_id: str):
    boleto_id = normalizar_boleto(boleto_id)
    with _lock:
        limpiar_reservas_expiradas()
        if boleto_id not in boletos:
            raise HTTPException(status_code=404, detail="Boleto inexistente")
        return vista_boleto(boleto_id, boletos[boleto_id])


@app.post("/api/configurar", status_code=201)
def configurar(config: Configuracion):
    with _lock:
        crear_boletos(config.cantidad)
        return {
            "mensaje": f"Sistema reiniciado con {config.cantidad} boletos",
            "total": config.cantidad,
        }


@app.post("/api/reservas", status_code=201)
def apartar(reserva: Reserva):
    cliente = reserva.cliente.strip()
    boleto_id = normalizar_boleto(reserva.boleto)

    with _lock:
        limpiar_reservas_expiradas()
        if boleto_id not in boletos:
            raise HTTPException(status_code=404, detail="Boleto inexistente")

        info = boletos[boleto_id]
        if info["estado"] != "DISPONIBLE":
            raise HTTPException(
                status_code=409,
                detail=f"{boleto_id} ya esta {info['estado']} por {info.get('cliente')}",
            )

        expira = ahora_utc() + timedelta(seconds=RESERVATION_SECONDS)
        info["estado"] = "APARTADO"
        info["cliente"] = cliente
        info["expira"] = expira.isoformat()
        guardar_estado()

        return {
            "mensaje": f"{boleto_id} apartado por {cliente}",
            "boleto": vista_boleto(boleto_id, info),
        }


@app.post("/api/compras")
def comprar(compra: Compra):
    cliente = compra.cliente.strip()
    boleto_id = normalizar_boleto(compra.boleto)

    with _lock:
        limpiar_reservas_expiradas()
        if boleto_id not in boletos:
            raise HTTPException(status_code=404, detail="Boleto inexistente")

        info = boletos[boleto_id]
        if info["estado"] != "APARTADO" or info.get("cliente") != cliente:
            raise HTTPException(
                status_code=409,
                detail=f"{boleto_id} no esta apartado por {cliente}",
            )

        info["estado"] = "VENDIDO"
        info["expira"] = None
        guardar_estado()

        return {
            "mensaje": f"{boleto_id} vendido a {cliente}",
            "boleto": vista_boleto(boleto_id, info),
        }


@app.delete("/api/reservas/{boleto_id}")
def cancelar(
    boleto_id: str,
    cliente: str = Query(min_length=1, max_length=50),
):
    boleto_id = normalizar_boleto(boleto_id)
    cliente = cliente.strip()

    with _lock:
        limpiar_reservas_expiradas()
        if boleto_id not in boletos:
            raise HTTPException(status_code=404, detail="Boleto inexistente")

        info = boletos[boleto_id]
        if info["estado"] != "APARTADO" or info.get("cliente") != cliente:
            raise HTTPException(
                status_code=409,
                detail=f"{boleto_id} no esta apartado por {cliente}",
            )

        info["estado"] = "DISPONIBLE"
        info["cliente"] = None
        info["expira"] = None
        guardar_estado()

        return {
            "mensaje": f"Reserva de {boleto_id} cancelada",
            "boleto": vista_boleto(boleto_id, info),
        }


@app.get("/api/salud")
def salud():
    return {"estado": "ok", "servicio": "boletos-rest"}

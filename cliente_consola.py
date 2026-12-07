import argparse
import os
import json
import requests

parser = argparse.ArgumentParser(description="Cliente de consola para la API REST de boletos")
parser.add_argument("accion", choices=["listar", "apartar", "comprar", "cancelar", "configurar"])
parser.add_argument("--servidor", default=os.getenv("API_URL", "http://127.0.0.1:8001"))
parser.add_argument("--cliente", default="Isaac")
parser.add_argument("--boleto", default="B1")
parser.add_argument("--cantidad", type=int, default=5)
args = parser.parse_args()

base = args.servidor.rstrip("/")

if args.accion == "listar":
    r = requests.get(f"{base}/api/boletos", timeout=10)
elif args.accion == "configurar":
    r = requests.post(f"{base}/api/configurar", json={"cantidad": args.cantidad}, timeout=10)
elif args.accion == "apartar":
    r = requests.post(
        f"{base}/api/reservas",
        json={"cliente": args.cliente, "boleto": args.boleto},
        timeout=10,
    )
elif args.accion == "comprar":
    r = requests.post(
        f"{base}/api/compras",
        json={"cliente": args.cliente, "boleto": args.boleto},
        timeout=10,
    )
else:
    r = requests.delete(
        f"{base}/api/reservas/{args.boleto}",
        params={"cliente": args.cliente},
        timeout=10,
    )

print("HTTP", r.status_code)
try:
    print(json.dumps(r.json(), indent=2, ensure_ascii=False))
except ValueError:
    print(r.text)

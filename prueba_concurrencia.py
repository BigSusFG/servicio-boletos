from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

BASE = "http://127.0.0.1:8000"
BOLETO = "B1"
CLIENTES = [f"Cliente{i}" for i in range(1, 6)]

# Reinicia la practica para que B1 este disponible.
r = requests.post(f"{BASE}/api/configurar", json={"cantidad": 5}, timeout=10)
print("Reinicio:", r.status_code, r.json())
print(f"\nCinco clientes intentan apartar {BOLETO} al mismo tiempo:\n")


def intentar(cliente):
    respuesta = requests.post(
        f"{BASE}/api/reservas",
        json={"cliente": cliente, "boleto": BOLETO},
        timeout=10,
    )
    data = respuesta.json()
    return cliente, respuesta.status_code, data.get("mensaje") or data.get("detail")


with ThreadPoolExecutor(max_workers=len(CLIENTES)) as executor:
    futuros = [executor.submit(intentar, c) for c in CLIENTES]
    for futuro in as_completed(futuros):
        cliente, codigo, mensaje = futuro.result()
        print(f"{cliente}: HTTP {codigo} -> {mensaje}")

print("\nEstado final:")
print(requests.get(f"{BASE}/api/boletos", timeout=10).json())

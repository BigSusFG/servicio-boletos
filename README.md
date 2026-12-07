# Practica 6 - Servicio Web REST de Boletos

Servicio web REST desarrollado con FastAPI para administrar boletos mediante HTTP y JSON. Incluye cliente web, cliente de consola, prueba de concurrencia y configuración para ejecutarse con Docker.

## Funciones
- Crear N boletos.
- Consultar todos los boletos o uno en particular.
- Apartar un boleto.
- Comprar un boleto previamente apartado por el mismo cliente.
- Cancelar una reservacion.
- Liberar automaticamente apartados vencidos.
- Probar concurrencia con cinco clientes intentando reservar el mismo boleto.
- Cliente web y cliente de consola.
- Swagger en `/docs`.
- Health check en `/api/salud`.

## API
- `GET /api/boletos`
- `GET /api/boletos/{id}`
- `POST /api/configurar`
- `POST /api/reservas`
- `POST /api/compras`
- `DELETE /api/reservas/{id}?cliente=Nombre`
- `GET /api/salud`

## Ejecutar con Docker Compose

### 1. Clonar o descargar el repositorio
```bash
git clone URL_DEL_REPOSITORIO
cd NOMBRE_DEL_REPOSITORIO
```

### 2. Crear configuracion local opcional
```bash
cp .env.example .env
```

En Windows PowerShell:
```powershell
Copy-Item .env.example .env
```

### 3. Construir y arrancar
```bash
docker compose up -d --build
```

### 4. Verificar contenedores
```bash
docker compose ps
```

### 5. Abrir la aplicacion
- Web: `http://localhost:8001`
- Swagger: `http://localhost:8001/docs`
- Health check: `http://localhost:8001/api/salud`

### 6. Ver logs
```bash
docker compose logs -f boletos
```

### 7. Detener
```bash
docker compose down
```

Para eliminar tambien los datos persistidos:
```bash
docker compose down -v
```

## Variables de entorno

| Variable | Valor por defecto | Descripcion |
|---|---:|---|
| `APP_PORT` | `8001` | Puerto publicado por Docker Compose. |
| `NUM_BOLETOS` | `5` | Cantidad inicial de boletos cuando no existe estado previo. |
| `RESERVA_SEGUNDOS` | `30` | Duracion de una reserva temporal. |
| `DATA_DIR` | `/data` en Docker | Carpeta donde se guarda `boletos.json`. |
| `PORT` | `8000` | Puerto interno utilizado por Uvicorn. |

Docker Compose utiliza un volumen llamado `boletos_data` para conservar `boletos.json` aunque el contenedor sea recreado.

## Ejecutar sin Docker

El servidor directo usa el puerto 8000; para clientes y pruebas define `API_URL=http://127.0.0.1:8000`.

### Instalar dependencias
```bash
python -m pip install -r requirements.txt
```

### Iniciar servidor
```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

## Cliente de consola
Con el servidor funcionando:

```bash
python cliente_consola.py listar
python cliente_consola.py configurar --cantidad 10
python cliente_consola.py apartar --cliente Isaac --boleto B1
python cliente_consola.py comprar --cliente Isaac --boleto B1
python cliente_consola.py cancelar --cliente Isaac --boleto B1
```

## Prueba de concurrencia
```bash
python prueba_concurrencia.py
```

Solo un cliente debe obtener HTTP 201; los demas deben recibir HTTP 409 al competir por el mismo boleto.

## Subir a GitHub
Desde la carpeta del proyecto:

```bash
git init
git add .
git commit -m "Dockeriza servicio REST de boletos"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/TU_REPOSITORIO.git
git push -u origin main
```

Si el repositorio ya existe localmente, omite `git init` y configura solamente el remoto que corresponda.

## Despliegue en nube

En una VM Ubuntu de AWS, Azure o GCP, instala Docker Engine, Compose y Git; clona la rama `cloud-ready` y ejecuta `docker compose up -d --build`. Por defecto se publica solo en loopback (127.0.0.1). Desde tu PC usa `ssh -L 8001:127.0.0.1:8001 usuario@IP_VM` y abre http://localhost:8001. Para acceso externo usa un proxy HTTPS con autenticacion; la API permite reiniciar el inventario y no debe exponerse sin proteccion. Conserva una sola replica y un solo worker porque el bloqueo y el estado residen en el proceso. La prueba de concurrencia reinicia el inventario: ejecutala solo sobre datos de demostracion. Para una URL remota, configura `API_URL` antes de ejecutar los scripts.


### Render
El proyecto incluye `render.yaml` y `Dockerfile`. Al conectar el repositorio en Render puede construirse directamente como servicio Docker. El endpoint de salud es `/api/salud`.

Importante: muchos servicios cloud usan almacenamiento efimero por defecto. Si necesitas conservar `boletos.json` despues de reinicios o nuevos despliegues, monta un disco persistente en `/data` o sustituye el archivo JSON por una base de datos administrada.

### Otras nubes
El mismo `Dockerfile` puede publicarse en servicios compatibles con contenedores, por ejemplo Azure Container Apps, Google Cloud Run, AWS App Runner/ECS o una VM con Docker. La imagen escucha el puerto indicado en la variable `PORT`.

## Estructura principal
```text
.
|-- app.py
|-- templates/
|-- static/
|-- cliente_consola.py
|-- prueba_concurrencia.py
|-- requirements.txt
|-- Dockerfile
|-- compose.yaml
|-- .dockerignore
|-- .env.example
|-- render.yaml
`-- README.md
```

## Persistencia
Fuera de Docker, el sistema guarda `boletos.json` en la carpeta del proyecto. Dentro de Docker usa `/data/boletos.json`, de modo que el codigo quede separado del estado de ejecucion.

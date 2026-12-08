# Cartera de Inversiones API

API backend para registrar y consultar una cartera de inversiones con datos ficticios. El proyecto sirve como portfolio para demostrar desarrollo backend, diseño de APIs, SQL y prácticas de seguridad.

## Estado

En desarrollo. El primer incremento implementa registro, login, logout y el perfil del usuario autenticado. La aplicación usa Python, FastAPI y PostgreSQL.

## Documentación

- [Forma de trabajo con Git](docs/forma-de-trabajo-git.md)
- [Diseño inicial del repositorio](docs/superpowers/specs/2026-12-05-cartera-inversiones-repo-design.md)
- [Diseño del MVP](docs/superpowers/specs/2026-12-05-cartera-mvp-design.md)
- [Diseño del primer incremento de autenticación](docs/superpowers/specs/2026-12-07-authentication-slice-design.md)

## Diseño técnico

- [Arquitectura del MVP](docs/arquitectura-mvp.md)
- [Modelo de datos](docs/modelo-datos-mvp.md)
- [Contrato REST](docs/api-rest-mvp.md)
- [Seguridad y pruebas](docs/seguridad-y-pruebas-mvp.md)

## Desarrollo local: autenticación

Requisitos: Python 3.11 o superior y Docker Compose. La base local usa PostgreSQL 17.

### Windows PowerShell

Desde la raíz del repositorio:

```powershell
python -m venv .venv
& "./.venv/Scripts/python.exe" -m pip install -e ".[dev]"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose config --quiet
docker compose up -d db
docker compose exec db pg_isready -U cartera -d cartera_dev

$env:DATABASE_URL = "postgresql://cartera:local-development-only@localhost:5433/cartera_dev"
$env:YOYO_DATABASE_URL = "postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_dev"
& "./.venv/Scripts/yoyo.exe" apply

docker compose exec db createdb -U cartera cartera_test
$env:YOYO_DATABASE_URL = "postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_test"
& "./.venv/Scripts/yoyo.exe" apply
$env:TEST_DATABASE_URL = "postgresql://cartera:local-development-only@localhost:5433/cartera_test"
& "./.venv/Scripts/python.exe" -m pytest
```

En otra terminal PowerShell, iniciar la API:

```powershell
$env:DATABASE_URL = "postgresql://cartera:local-development-only@localhost:5433/cartera_dev"
& "./.venv/Scripts/python.exe" -m uvicorn cartera_api.main:app --reload --host 127.0.0.1 --port 8000
```

La documentación interactiva queda disponible en `http://127.0.0.1:8000/docs`.

### Linux/macOS

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -e '.[dev]'
test -f .env || cp .env.example .env
docker compose config --quiet
docker compose up -d db
docker compose exec db pg_isready -U cartera -d cartera_dev

export DATABASE_URL='postgresql://cartera:local-development-only@localhost:5433/cartera_dev'
export YOYO_DATABASE_URL='postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_dev'
./.venv/bin/yoyo apply

docker compose exec db createdb -U cartera cartera_test
export YOYO_DATABASE_URL='postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_test'
./.venv/bin/yoyo apply
export TEST_DATABASE_URL='postgresql://cartera:local-development-only@localhost:5433/cartera_test'
./.venv/bin/python -m pytest
```

En otra terminal, vuelve a establecer `DATABASE_URL` con la base de desarrollo y ejecuta:

```bash
export DATABASE_URL='postgresql://cartera:local-development-only@localhost:5433/cartera_dev'
./.venv/bin/python -m uvicorn cartera_api.main:app --reload --host 127.0.0.1 --port 8000
```

### API de autenticación

- `POST /api/v1/auth/register` — crea un usuario `USER` y su cartera.
- `POST /api/v1/auth/login` — devuelve un bearer token opaco válido durante 30 minutos.
- `POST /api/v1/auth/logout` — revoca la sesión del bearer actual.
- `GET /api/v1/me` — devuelve el perfil autenticado.

Los datos y la contraseña de `.env.example` son sólo para desarrollo local. `.env` está ignorado por Git; no reemplazar estos valores con credenciales reales compartidas ni reutilizarlos fuera de la base local.

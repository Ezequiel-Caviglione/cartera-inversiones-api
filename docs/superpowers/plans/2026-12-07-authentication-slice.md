# Authentication Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar registro, login, logout y perfil autenticado con PostgreSQL, sesiones bearer revocables y pruebas de integración.

**Architecture:** Aplicación síncrona FastAPI bajo `src/cartera_api`, SQL parametrizado por Psycopg 3 y un pool creado/cerrado en el lifespan. Yoyo aplica migraciones SQL versionadas; Docker Compose administra sólo PostgreSQL. Las rutas de autenticación usan servicios pequeños y las consultas SQL quedan en un módulo de repositorio.

**Tech Stack:** Python 3.11+, FastAPI, Uvicorn, Psycopg 3 (`psycopg[binary,pool]`), Yoyo Migrations, `pwdlib[argon2]`, Pydantic `EmailStr` + `email-validator`, pytest, HTTPX2, PostgreSQL 17, Docker Compose.

## Global Constraints

- «Proyecto Python 3.11 o superior, FastAPI síncrono, Psycopg 3 síncrono y SQL parametrizado.»
- «PostgreSQL local mediante Docker Compose; la aplicación y las pruebas se ejecutan desde el entorno virtual Python del host.»
- «Migraciones de esquema SQL versionadas administradas por Yoyo.»
- «Registro, inicio y cierre de sesión, y `GET /api/v1/me`.»
- «Hash de contraseñas Argon2id, sesiones bearer opacas revocables y validación de permisos.»
- «Validar email, normalizarlo a minúsculas y quitar espacios, y exigir contraseña de 12 a 128 caracteres.»
- «Después del quinto fallo, intentos posteriores desde esa IP responden `429` con `Retry-After`. No bloquear cuentas.»
- «No incluye activos, cotizaciones, operaciones financieras, carteras consultables, endpoints administrativos, verificación de correo ni recuperación de contraseña.»
- El bearer token dura 30 minutos; sólo su SHA-256 se guarda en PostgreSQL; login/logout son los únicos que emiten/revocan sesiones.
- El limitador de login es en memoria para una instancia y un worker; no aceptar `X-Forwarded-For` sin configurar un proxy confiable.
- `.env` contiene exclusivamente credenciales locales de desarrollo, está ignorado por Git y no se usa como almacén de secretos de producción.

---

## File Structure

- `pyproject.toml` — paquete, dependencias y configuración de pytest.
- `.gitignore` — conservar `.worktrees/` y agregar `.venv/`, `.env`, `__pycache__/`, `.pytest_cache/`, `*.egg-info/`, `build/` y `dist/`.
- `.env.example` — variables locales de PostgreSQL; valores de ejemplo, no credenciales reales.
- `compose.yaml` — servicio PostgreSQL 17, puerto host 5433, volumen y health check.
- `yoyo.ini`, `migrations/` — URL PostgreSQL de Yoyo desde `YOYO_DATABASE_URL`, migraciones SQL y rollback.
- `src/cartera_api/config.py` — `Settings.from_env()` y `DATABASE_URL`.
- `src/cartera_api/database.py` — pool Psycopg síncrono y dependencia `get_pool(request)`.
- `src/cartera_api/main.py` — `create_app(settings)` y lifespan.
- `src/cartera_api/errors.py` — errores de dominio y respuestas HTTP seguras.
- `src/cartera_api/auth/schemas.py` — modelos Pydantic de request/response.
- `src/cartera_api/auth/security.py` — hashing Argon2id y emisión/digest de token.
- `src/cartera_api/auth/rate_limit.py` — limitador thread-safe de intentos por IP.
- `src/cartera_api/auth/repository.py` — SQL parametrizado para usuarios, carteras y sesiones.
- `src/cartera_api/auth/service.py` — reglas de registro, autenticación, sesión y logout.
- `src/cartera_api/auth/routes.py` — endpoints de registro, login, logout y perfil.
- `tests/conftest.py` — valida `TEST_DATABASE_URL` y crea el cliente dentro del lifespan.
- `tests/unit/test_config.py` — asegura que `DATABASE_URL` sea obligatoria.
- `tests/unit/` — hashing, validación y limitador.
- `tests/integration/` — endpoints y estado PostgreSQL real.
- `README.md` — comandos reproducibles para Windows PowerShell y POSIX.

## Task 1: Crear el paquete, PostgreSQL local, migración y pool

**Files:**
- Create: `pyproject.toml`
- Modify: `.gitignore`
- Create: `.env.example`
- Create: `compose.yaml`
- Create: `yoyo.ini`
- Create: `migrations/0001_auth_tables.sql`
- Create: `migrations/0001_auth_tables.rollback.sql`
- Create: `src/cartera_api/__init__.py`
- Create: `src/cartera_api/config.py`
- Create: `src/cartera_api/database.py`
- Create: `src/cartera_api/main.py`
- Create: `tests/conftest.py`
- Create: `tests/unit/test_config.py`
- Create: `tests/integration/test_database_lifecycle.py`

**Interfaces:**
- `Settings.from_env() -> Settings` lee `DATABASE_URL` y rechaza una variable ausente o vacía.
- `create_app(settings: Settings | None = None) -> FastAPI` resuelve `Settings.from_env()` durante el lifespan si no se inyectaron settings, abre el pool, lo guarda en `app.state.pool` y lo cierra al apagar.
- `get_pool(request: Request) -> ConnectionPool` devuelve `request.app.state.pool`.
- El fixture `test_settings` usa `TEST_DATABASE_URL`, cuyo nombre de base debe ser exactamente `cartera_test`.

- [ ] Crear `pyproject.toml` con `requires-python = ">=3.11"`, backend `setuptools.build_meta`, layout `src`, dependencias runtime `fastapi`, `uvicorn`, `psycopg[binary,pool]`, `pwdlib[argon2]`, `email-validator`, `yoyo-migrations` y extra `dev` con `pytest` y `httpx2`.
- [ ] Agregar al `pyproject.toml` `[tool.setuptools.packages.find] where = ["src"]` y `[tool.pytest.ini_options] testpaths = ["tests"]`.

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "cartera-inversiones-api"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi",
  "uvicorn",
  "psycopg[binary,pool]",
  "pwdlib[argon2]",
  "email-validator",
  "yoyo-migrations",
]

[project.optional-dependencies]
dev = ["pytest", "httpx2"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] Crear `src/cartera_api/__init__.py` vacío y ejecutar `python -m pip install -e ".[dev]"` para instalar las dependencias de la tarea.
- [ ] Crear `tests/unit/test_config.py`:

```python
import pytest

from cartera_api.config import Settings


def test_settings_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        Settings.from_env()
```

- [ ] Ejecutar `python -m pytest tests/unit/test_config.py -q` y confirmar FAIL con `ModuleNotFoundError: cartera_api.config`.
- [ ] Implementar `Settings` como `@dataclass(frozen=True)` con `database_url: str`; `Settings.from_env()` lee `DATABASE_URL` y lanza `RuntimeError("DATABASE_URL is required")` cuando falta.
- [ ] Ejecutar la prueba de configuración y confirmar PASS.
- [ ] Crear `tests/conftest.py` con fixture que no permite usar la base de desarrollo:

```python
import os
from urllib.parse import urlsplit

import pytest

from cartera_api.config import Settings


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    database_url = os.environ.get("TEST_DATABASE_URL", "")
    parsed = urlsplit(database_url)
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.path.removeprefix("/") != "cartera_test":
        pytest.exit("Set TEST_DATABASE_URL to local PostgreSQL database cartera_test")
    return Settings(database_url=database_url)
```

- [ ] Agregar primero esta prueba de integración para el ciclo de vida:

```python
from fastapi.testclient import TestClient

from cartera_api.main import create_app


def test_lifespan_opens_postgres_pool(test_settings):
    app = create_app(test_settings)

    with TestClient(app):
        with app.state.pool.connection() as conn:
            assert conn.execute("SELECT 1").fetchone() == (1,)
```

- [ ] Ejecutar `python -m pytest tests/integration/test_database_lifecycle.py -q` antes de implementar `main.py` y confirmar FAIL con `ModuleNotFoundError: cartera_api.main`.
- [ ] Implementar `create_app(settings: Settings | None = None)` para resolver `Settings.from_env()` dentro del lifespan si no se inyectaron settings, no durante el import global.
- [ ] Implementar pool con `ConnectionPool(conninfo=settings.database_url, min_size=1, max_size=5, open=False)`, llamar `pool.open(wait=True, timeout=5)` durante startup y `pool.close()` en `finally`; guardar la referencia en `app.state.pool`.
- [ ] Añadir `.gitignore` con las reglas indicadas en File Structure, preservando `.worktrees/`.
- [ ] Añadir `.env.example` con `POSTGRES_DB=cartera_dev`, `POSTGRES_USER=cartera` y `POSTGRES_PASSWORD=local-development-only`; crear `.env` sólo localmente desde el ejemplo, nunca versionarlo.
- [ ] Crear `compose.yaml` con imagen `postgres:17`, mapeo `5433:5432`, volumen con nombre y este health check:

```yaml
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?Copy .env.example to .env}
      POSTGRES_USER: ${POSTGRES_USER:?Copy .env.example to .env}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Copy .env.example to .env}
    ports:
      - "5433:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 5s

volumes:
  postgres_data:
```

- [ ] Crear `yoyo.ini`:

```ini
[DEFAULT]
sources = %(here)s/migrations
database = %(YOYO_DATABASE_URL)s
batch_mode = on
```
- [ ] Crear migración `0001_auth_tables.sql` con:

```sql
-- Create authentication tables.
-- depends:

CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    role text NOT NULL DEFAULT 'USER' CHECK (role IN ('USER', 'ADMIN')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE portfolios (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL UNIQUE REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES users(id),
    token_digest bytea NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX sessions_user_id_idx ON sessions(user_id);
```

- [ ] Crear `migrations/0001_auth_tables.rollback.sql`:

```sql
DROP TABLE sessions;
DROP TABLE portfolios;
DROP TABLE users;
```

Ejecutar rollback sólo en la base desechable `cartera_test`.
- [ ] En Windows copiar `.env.example` a `.env`, instalar con `python -m pip install -e ".[dev]"`, iniciar Postgres con `docker compose up -d db` y esperar `docker compose exec db pg_isready -U cartera -d cartera_dev`.
- [ ] Aplicar migración en desarrollo con `$env:YOYO_DATABASE_URL = "postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_dev"; yoyo apply`; crear test DB con `docker compose exec db createdb -U cartera cartera_test`, luego cambiar `YOYO_DATABASE_URL` a `.../cartera_test` y aplicar la migración allí.
- [ ] En la base `cartera_test` validar reversibilidad con `yoyo rollback --revision 0001_auth_tables` seguido de `yoyo apply`; no ejecutar rollback sobre `cartera_dev`.
- [ ] Ejecutar la prueba enfocada; esperar PASS y confirmar que la conexión se obtiene dentro del lifespan.
- [ ] Confirmar que `docker compose config --quiet` finaliza con exit code 0.
- [ ] Commit: `chore: scaffold FastAPI and PostgreSQL development`.

## Task 2: Implementar registro seguro y alta atómica

**Files:**
- Create: `src/cartera_api/errors.py`
- Create: `src/cartera_api/auth/__init__.py`
- Create: `src/cartera_api/auth/schemas.py`
- Create: `src/cartera_api/auth/security.py`
- Create: `src/cartera_api/auth/repository.py`
- Create: `src/cartera_api/auth/service.py`
- Create: `src/cartera_api/auth/routes.py`
- Modify: `src/cartera_api/main.py`
- Modify: `tests/conftest.py`
- Test: `tests/unit/test_password_hashing.py`
- Test: `tests/integration/test_registration.py`

**Interfaces:**
- `RegisterRequest`: `email: EmailStr`, `password: str` con min 12 y max 128.
- `UserResponse`: `id: UUID`, `email: str`, `role: Literal["USER", "ADMIN"]`.
- `UserRecord(id: UUID, email: str, role: str, password_hash: str)` es el resultado del lookup interno; nunca se serializa directamente.
- `ApiError(status_code: int, code: str, message: str, headers: Mapping[str, str] | None = None)` serializa el envelope común y puede propagar headers como `Retry-After`.
- `hash_password(password: str) -> str` y `verify_password(password: str, password_hash: str) -> bool` usan `PasswordHash.recommended()` de `pwdlib`.
- `create_user_with_portfolio(pool, email: str, password_hash: str) -> UserRecord` inserta usuario y cartera en una transacción.
- `POST /api/v1/auth/register` devuelve 201, 409 para email duplicado y 422 para request inválido.

- [ ] Escribir primero `test_hash_is_argon2id_and_does_not_store_plaintext`, que hashea `"Fake-Portfolio-Password-123!"`, verifica el password correcto y comprueba que la cadena guardada contiene `$argon2id$` pero no el password original.
- [ ] Usar esta prueba unitaria:

```python
from cartera_api.auth.security import hash_password, verify_password


def test_hash_is_argon2id_and_does_not_store_plaintext():
    password = "Fake-Portfolio-Password-123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert "$argon2id$" in password_hash
    assert verify_password(password, password_hash)
    assert not verify_password("Different-Password-123!", password_hash)
```

- [ ] Ejecutar `python -m pytest tests/unit/test_password_hashing.py -q` y confirmar FAIL porque el módulo todavía no existe.
- [ ] Implementar hasher con `PasswordHash.recommended()` y verificación a través de `PasswordHash.verify()`; no registrar password ni hash.
- [ ] Escribir integración para POST register y consultar con SQL que existe una fila `users` con email normalizado/rol `USER` y una fila `portfolios` ligada a su ID.
- [ ] Implementar fixtures para que cada test de integración abra/cierre lifespan y limpie sólo la base `cartera_test`:

```python
import pytest
from fastapi.testclient import TestClient

from cartera_api.main import create_app


@pytest.fixture
def client(test_settings):
    app = create_app(test_settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def clean_auth_tables(client):
    with client.app.state.pool.connection() as conn:
        conn.execute("TRUNCATE sessions, portfolios, users CASCADE")
```

- [ ] Usar este test de registro como integración mínima:

```python
def test_register_creates_user_and_portfolio(client, clean_auth_tables):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "Ana@Example.test", "password": "Fake-Portfolio-Password-123!"},
    )

    assert response.status_code == 201
    assert response.json()["role"] == "USER"
    assert response.json()["email"] == "ana@example.com"
    with client.app.state.pool.connection() as conn:
        row = conn.execute(
            """
            SELECT u.role, u.password_hash, p.user_id = u.id
            FROM users AS u
            JOIN portfolios AS p ON p.user_id = u.id
            WHERE u.email = %s
            """,
            ("ana@example.com",),
        ).fetchone()
    assert row is not None
    assert row[0] == "USER"
    assert row[1] != "Fake-Portfolio-Password-123!"
    assert "$argon2id$" in row[1]
    assert row[2] is True
```

- [ ] Agregar test de email duplicado con una sola variación de case/espacios y comprobar que hay exactamente un usuario y una cartera al final:

```python
def test_register_normalizes_email_and_rejects_duplicate(client, clean_auth_tables):
    payload = {"password": "Fake-Portfolio-Password-123!"}
    assert client.post("/api/v1/auth/register", json={**payload, "email": "ana@example.com"}).status_code == 201

    duplicate = client.post(
        "/api/v1/auth/register",
        json={**payload, "email": " Ana@Example.com "},
    )

    assert duplicate.status_code == 409
    with client.app.state.pool.connection() as conn:
        assert conn.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM portfolios").fetchone()[0] == 1
```

- [ ] Ejecutar `python -m pytest tests/integration/test_registration.py -q` y confirmar FAIL antes de crear la ruta.
- [ ] Implementar `create_user_with_portfolio` usando `with pool.connection() as conn` y SQL con `%s`; insertar usuario con `RETURNING id, email, role` y luego cartera, dentro del mismo contexto transaccional.
- [ ] Convertir únicamente `psycopg.errors.UniqueViolation` cuyo `exc.diag.constraint_name == "users_email_key"` a `ApiError(status_code=409, code="email_already_registered", message="No se pudo completar el registro.")`; volver a lanzar cualquier otra violación y dejar que el context manager haga rollback.
- [ ] Definir request models con `ConfigDict(extra="forbid")`, `EmailStr` (dependencia `email-validator`) y `Annotated[str, Field(min_length=12, max_length=128)]`; normalizar email con un `field_validator(mode="before")`:

```python
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: Annotated[str, Field(min_length=12, max_length=128)]

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) else value
```

- [ ] Definir `LoginRequest` con el mismo `email` normalizado, password de 12–128 caracteres y `extra="forbid"`.
- [ ] Montar router `/api/v1/auth` y crear en registro siempre rol `USER`; el JSON no acepta `role`, `user_id` ni `portfolio_id`.
- [ ] Instalar handler para `ApiError` y `RequestValidationError`: ambos devuelven el envelope `{ "error": { "code": "...", "message": "..." } }`; validation añade `fields` con `loc` y `type`, nunca `input`; el handler de `ApiError` propaga `headers`.
- [ ] Verificar casos: alta válida `201`; la misma dirección normalizada vuelve `409`; password de 11 y 129 caracteres y email inválido devuelven 422; la respuesta no contiene hash.
- [ ] Verificar que un password inválido no vuelve reflejado en el body de error: enviar `password = "secreto1"`, comprobar `status_code == 422` y `"secreto1" not in response.text`.
- [ ] Verificar que enviar `role: "ADMIN"` devuelve 422 por `extra="forbid"` y no inserta usuario ni cartera.
- [ ] Ejecutar pruebas unitarias e integración de registro; esperar PASS.
- [ ] Commit: `feat: register users with isolated portfolios`.

## Task 3: Implementar login, sesiones y limitador

**Files:**
- Modify: `src/cartera_api/auth/schemas.py`
- Modify: `src/cartera_api/auth/security.py`
- Modify: `src/cartera_api/auth/repository.py`
- Modify: `src/cartera_api/auth/service.py`
- Create: `src/cartera_api/auth/rate_limit.py`
- Modify: `src/cartera_api/auth/routes.py`
- Modify: `src/cartera_api/errors.py`
- Test: `tests/unit/test_login_rate_limit.py`
- Test: `tests/integration/test_login.py`

**Interfaces:**
- `LoginRateLimiter(max_attempts: int = 5, window_seconds: int = 900, clock: Callable[[], float] = time.monotonic)`.
- `LoginRateLimiter.begin_attempt(ip: str) -> int | None` reserva atómicamente un intento o devuelve segundos para `Retry-After`; `reset(ip: str) -> None` limpia fallos tras login correcto. Ambas operaciones usan el mismo `threading.Lock`.
- `make_bearer_token() -> tuple[str, bytes]` devuelve el bearer plano una vez y el digest SHA-256 en bytes.
- `create_session(pool, user_id: UUID, token_digest: bytes, expires_at: datetime) -> None`.
- `AuthenticatedUser(id: UUID, email: str, role: str, session_id: UUID, token_digest: bytes)` es la identidad de una sesión activa.
- `get_active_session_user(pool, token_digest: bytes, now: datetime) -> AuthenticatedUser | None`.
- `POST /api/v1/auth/login` devuelve `{access_token, token_type: "bearer", expires_at}`.

- [ ] Escribir primero tests unitarios con reloj falso: cinco intentos reservados desde una IP dentro de 900 segundos hacen que `begin_attempt(ip)` permita esos intentos; el sexto devuelve segundos positivos para `Retry-After`; al avanzar el reloj más de 900 segundos vuelve a permitir y otra IP mantiene su propio contador.
- [ ] Usar una prueba del limitador con reloj inyectado:

```python
def test_login_limiter_blocks_after_five_and_expires_window():
    now = [0.0]
    limiter = LoginRateLimiter(clock=lambda: now[0])

    for _ in range(5):
        assert limiter.begin_attempt("198.51.100.10") is None
    assert limiter.begin_attempt("198.51.100.10") is not None
    assert limiter.begin_attempt("198.51.100.11") is None

    now[0] = 901.0
    assert limiter.begin_attempt("198.51.100.10") is None
```

- [ ] Ejecutar `python -m pytest tests/unit/test_login_rate_limit.py -q` y confirmar FAIL porque el limitador no existe.
- [ ] Implementar `begin_attempt` con `collections.deque`, poda de timestamps anteriores a `clock() - window_seconds` y `threading.Lock`; bajo el mismo lock, si ya hay cinco marcas retorna `ceil(oldest + window_seconds - now)`, de lo contrario agrega el timestamp y retorna `None`. Cada `min(window_seconds, 60)` segundos barrer expirados de todas las IPs y eliminar colas vacías para limitar retención de memoria.
- [ ] Escribir integración para crear usuario, login correcto, verificar `token_type`, vencimiento cercano a 30 minutos y comprobar que `SHA256(access_token)` coincide con `sessions.token_digest` sin guardar el token plano.
- [ ] Usar este test de login para verificar el contrato feliz y el digest:

```python
import hashlib
from datetime import datetime, timedelta, timezone


def test_login_returns_bearer_but_stores_only_digest(client, clean_auth_tables):
    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"
    with client.app.state.pool.connection() as conn:
        row = conn.execute(
            "SELECT token_digest, expires_at FROM sessions"
        ).fetchone()
    assert row[0] == hashlib.sha256(token.encode("utf-8")).digest()
    assert token.encode() not in row[0]
    now = datetime.now(timezone.utc)
    assert now + timedelta(minutes=29) < row[1] < now + timedelta(minutes=31)
```

- [ ] Escribir test de credenciales inválidas que compara status, `error.code` y `error.message` para email inexistente y contraseña incorrecta; ambos deben ser 401 idénticos:

```python
def test_invalid_credentials_have_identical_error(client, clean_auth_tables):
    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    wrong_password = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Wrong-Fake-Password-123!"},
    )

    assert unknown.status_code == wrong_password.status_code == 401
    assert unknown.json()["error"] == wrong_password.json()["error"]
```

- [ ] Ejecutar `python -m pytest tests/integration/test_login.py -q` y confirmar FAIL antes del endpoint de login.
- [ ] Implementar login: normalizar email, consultar usuario, verificar el hash; si no existe, verificar contra un hash ficticio creado una vez al iniciar el servicio; no incrementar errores por requests que fallaron validación 422.
- [ ] Obtener la IP inmediata desde `request.client.host` (o `"unknown"` si no está disponible); no confiar en `X-Forwarded-For`.
- [ ] Guardar una instancia del limitador en `app.state.login_limiter` y exponer `get_login_rate_limiter(request)`. En login llamar `begin_attempt(ip)` antes de verificar credenciales; si devuelve segundos lanzar `ApiError(429, "rate_limited", "Demasiados intentos.", {"Retry-After": str(seconds)})`; credenciales incorrectas devuelven el error genérico 401; login correcto llama `reset(ip)`.
- [ ] Generar bearer con `secrets.token_urlsafe(32)`, guardar `hashlib.sha256(token.encode("utf-8")).digest()` y vencimiento UTC de 30 minutos; la sesión se inserta en una transacción.
- [ ] Añadir test API: tras cinco `401` desde la misma IP, el intento siguiente devuelve `429` y header `Retry-After`; un login válido limpia los fallos de esa IP:

```python
def test_login_rate_limit_returns_retry_after(client, clean_auth_tables):
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "Fake-Portfolio-Password-123!"},
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["Retry-After"]) <= 900
```

- [ ] Ejecutar pruebas unitarias de limitador e integración de login; esperar PASS.
- [ ] Commit: `feat: add revocable bearer login sessions`.

## Task 4: Proteger rutas, logout y perfil

**Files:**
- Modify: `src/cartera_api/auth/schemas.py`
- Modify: `src/cartera_api/auth/repository.py`
- Modify: `src/cartera_api/auth/service.py`
- Modify: `src/cartera_api/auth/routes.py`
- Test: `tests/integration/test_authenticated_profile.py`

**Interfaces:**
- `get_current_user(request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> AuthenticatedUser`; `bearer = HTTPBearer(auto_error=False)`.
- `revoke_session(pool, token_digest: bytes, now: datetime) -> None`.
- `GET /api/v1/me` devuelve `UserResponse`; `POST /api/v1/auth/logout` devuelve 204.

- [ ] Escribir integración donde `GET /api/v1/me` sin bearer devuelve 401 en envelope y con login válido devuelve sólo `id`, `email` y `role`.
- [ ] Usar este test de sesión/perfil para fijar el comportamiento de logout:

```python
def test_logout_revokes_only_presented_session(client, clean_auth_tables):
    missing_token = client.get("/api/v1/me")
    assert missing_token.status_code == 401

    client.post(
        "/api/v1/auth/register",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    )
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "Fake-Portfolio-Password-123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    profile = client.get("/api/v1/me", headers=headers)
    logout = client.post("/api/v1/auth/logout", headers=headers)
    after_logout = client.get("/api/v1/me", headers=headers)

    assert profile.status_code == 200
    assert set(profile.json()) == {"id", "email", "role"}
    assert logout.status_code == 204
    assert after_logout.status_code == 401
```

- [ ] Ejecutar `python -m pytest tests/integration/test_authenticated_profile.py -q` y confirmar FAIL antes de la dependencia bearer.
- [ ] Implementar bearer dependency con `HTTPBearer(auto_error=False)`; hash SHA-256 del token presentado, consultar sesión `revoked_at IS NULL AND expires_at > now()` y join a `users`.
- [ ] Si credenciales bearer son ausentes, malformadas, expiradas, revocadas o no encontradas, devolver el mismo 401 genérico; no aceptar IDs de usuario desde query/body.
- [ ] Implementar logout como update parametrizado `SET revoked_at = now() WHERE token_digest = %s AND revoked_at IS NULL`; exigir sesión autenticada y responder 204.
- [ ] Verificar login → `/me` 200, logout 204, mismo token → `/me` 401, token aleatorio → 401, `/me?user_id=<uuid>` no cambia el usuario devuelto.
- [ ] Ejecutar pruebas de perfil y todas las pruebas auth actuales; esperar PASS.
- [ ] Commit: `feat: protect profile and revoke sessions`.

## Task 5: Completar integración, instrucciones locales y revisión

**Files:**
- Modify: `README.md`
- Modify: `tests/conftest.py`
- Create/Modify: `tests/integration/test_auth_security.py`
- Review: `src/cartera_api/`
- Review: `migrations/`

- [ ] Configurar `TEST_DATABASE_URL`; antes de abrir el pool exigir que el nombre de base sea exactamente `cartera_test`, de lo contrario fallar con mensaje que diga cómo crear/configurar la base.
- [ ] Revisar que `client` use `TestClient(app)` como context manager para disparar lifespan y que `clean_auth_tables` limpie sólo `sessions`, `portfolios` y `users` de `cartera_test`.
- [ ] Agregar integración de expiración: establecer `sessions.expires_at` en el pasado en la base test y comprobar que `/me` devuelve 401.
- [ ] Agregar integración que manda `role: "ADMIN"` en el body de registro; `extra="forbid"` debe devolver 422 y no debe crear usuario ni cartera.
- [ ] Agregar prueba de que log output y responses no contienen contraseña ni token digest; la respuesta de login sí contiene el bearer una sola vez.
- [ ] Documentar setup en README con estas secuencias: crear `.venv`, `pip install -e ".[dev]"`, copiar `.env.example` a `.env`, `docker compose up -d db`, comprobar `pg_isready`, crear `cartera_test`, definir `DATABASE_URL`, `YOYO_DATABASE_URL` y `TEST_DATABASE_URL`, ejecutar `yoyo apply` para `cartera_dev` y `cartera_test`, correr `python -m uvicorn cartera_api.main:app --reload --port 8000` en una terminal y `python -m pytest` en otra.
- [ ] Incluir comandos PowerShell y POSIX con los valores locales exactos del ejemplo:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
docker compose up -d db

$env:DATABASE_URL = "postgresql://cartera:local-development-only@localhost:5433/cartera_dev"
$env:YOYO_DATABASE_URL = "postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_dev"
docker compose exec db createdb -U cartera cartera_test
yoyo apply
$env:YOYO_DATABASE_URL = "postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_test"
yoyo apply
$env:TEST_DATABASE_URL = "postgresql://cartera:local-development-only@localhost:5433/cartera_test"
python -m uvicorn cartera_api.main:app --reload --port 8000
python -m pytest
```

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
docker compose up -d db

export DATABASE_URL='postgresql://cartera:local-development-only@localhost:5433/cartera_dev'
export YOYO_DATABASE_URL='postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_dev'
docker compose exec db createdb -U cartera cartera_test
export YOYO_DATABASE_URL='postgresql+psycopg://cartera:local-development-only@localhost:5433/cartera_test'
yoyo apply
export TEST_DATABASE_URL='postgresql://cartera:local-development-only@localhost:5433/cartera_test'
python -m uvicorn cartera_api.main:app --reload --port 8000
python -m pytest
```
- [ ] Verificar `docker compose config --quiet`, `docker compose exec db pg_isready -U cartera -d cartera_dev`, `python -m pytest`, `git diff --check` y que `.env` no aparezca en `git status`.
- [ ] En `cartera_test` correr `yoyo rollback --revision 0001_auth_tables` y luego `yoyo apply`; confirmar que la migración vuelve a figurar aplicada con `yoyo list`.
- [ ] Revisar los 10 criterios de aceptación en `docs/superpowers/specs/2026-12-07-authentication-slice-design.md`; no añadir endpoints de activos/operaciones ni rutas administrativas.
- [ ] Commit: `test: cover auth security and document local setup`.

## Final Verification

- [ ] La suite `python -m pytest` pasa con `TEST_DATABASE_URL` apuntando a `cartera_test`.
- [ ] Compose informa PostgreSQL healthy y el pool FastAPI conecta durante lifespan.
- [ ] `yoyo list` indica la migración auth aplicada tanto en desarrollo como en test.
- [ ] Ninguna respuesta o log contiene contraseñas, tokens almacenados ni SQL/stack traces.
- [ ] `git status --short` no muestra `.env`, archivos compilados ni cambios sin revisar.
- [ ] El README describe comandos de Windows y POSIX y no incluye credenciales productivas.

## Referencias de documentación

- FastAPI lifespan/testing: https://fastapi.tiangolo.com/advanced/testing-events/
- FastAPI HTTP bearer: https://fastapi.tiangolo.com/reference/security/
- FastAPI password hashing/Argon2: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- Pydantic `EmailStr` y `field_validator(mode="before")`: https://docs.pydantic.dev/latest/concepts/validators/
- Psycopg 3 pool y transacciones: https://www.psycopg.org/psycopg3/docs/advanced/pool.html
- Yoyo migration SQL/CLI/Psycopg 3: https://ollycope.com/software/yoyo/latest/
- Docker Compose healthcheck: https://docs.docker.com/reference/compose-file/services/#healthcheck
- PostgreSQL `pg_isready`: https://www.postgresql.org/docs/17/app-pg-isready.html

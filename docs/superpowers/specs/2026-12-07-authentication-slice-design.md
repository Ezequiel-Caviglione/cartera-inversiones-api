# Diseño del primer incremento: autenticación y perfil

## Objetivo

Implementar la base ejecutable de la API y completar el primer flujo vertical: registro, login, logout y consulta del perfil autenticado, con PostgreSQL real y pruebas repetibles.

## Alcance

Incluye:

- Proyecto Python 3.11 o superior, FastAPI síncrono, Psycopg 3 síncrono y SQL parametrizado.
- PostgreSQL local mediante Docker Compose; la aplicación y las pruebas se ejecutan desde el entorno virtual Python del host.
- Migraciones de esquema SQL versionadas administradas por Yoyo.
- Registro, inicio y cierre de sesión, y `GET /api/v1/me`.
- Hash de contraseñas Argon2id, sesiones bearer opacas revocables y validación de permisos.
- Pruebas unitarias y de integración contra una base PostgreSQL separada para tests.

No incluye activos, cotizaciones, operaciones financieras, carteras consultables, endpoints administrativos, verificación de correo ni recuperación de contraseña.

## Estructura propuesta

- `pyproject.toml` — metadatos del paquete, dependencias y configuración de pytest.
- `src/cartera_api/main.py` — fábrica/aplicación FastAPI y ciclo de vida.
- `src/cartera_api/config.py` — lectura y validación de configuración desde variables de entorno.
- `src/cartera_api/database.py` — pool síncrono de Psycopg abierto/cerrado en el lifespan.
- `src/cartera_api/auth/routes.py` — rutas y esquemas HTTP de auth/perfil.
- `src/cartera_api/auth/service.py` — reglas de registro, login, logout y limitación de intentos.
- `src/cartera_api/auth/repository.py` — consultas SQL parametrizadas para usuarios, carteras y sesiones.
- `migrations/` y `yoyo.ini` — revisiones SQL upgrade/rollback y configuración del runner.
- `compose.yaml` y `.env.example` — PostgreSQL 17 local, volumen persistente y health check.
- `tests/` — pruebas unitarias y de integración.
- `README.md` — instalación, configuración, ejecución de base, migraciones y pruebas.

## Configuración de desarrollo

- Python mínimo: 3.11; entorno con `python -m venv .venv` y dependencias instaladas con `pip` desde `pyproject.toml`.
- Compose ejecuta solamente PostgreSQL en el puerto host 5433, con nombre de base/usuario de desarrollo y volumen persistente.
- `.env.example` contiene valores exclusivamente locales; el archivo `.env` real se ignora en Git. La aplicación recibe `DATABASE_URL`; Yoyo usa `YOYO_DATABASE_URL` con el esquema de URL Psycopg 3.
- FastAPI/Uvicorn, pruebas y migraciones se ejecutan desde `.venv`. PostgreSQL debe informar estado listo mediante `pg_isready` antes de correrlas.
- `TEST_DATABASE_URL` apunta a una base distinta, llamada `cartera_test`; el fixture de pruebas aborta si la URL no identifica esa base para no limpiar por accidente la base de desarrollo.

## Componentes y flujo

### Registro

1. Validar email, normalizarlo a minúsculas y quitar espacios, y exigir contraseña de 12 a 128 caracteres.
2. Derivar el hash Argon2id con `pwdlib`; nunca persistir la contraseña original.
3. En una transacción única, insertar el usuario con rol `USER` y su cartera única.
4. Responder `201` con ID, email y rol. Si el email ya existe, responder `409` sin incluir datos del registro existente.

### Login

1. Normalizar el email y consultar la cuenta.
2. Verificar Argon2id. Para un email inexistente, ejecutar la verificación contra un hash ficticio para reducir diferencias de tiempo observables.
3. Para credenciales correctas, generar un token aleatorio de alta entropía, guardar solamente SHA-256 del token y asociar la sesión al usuario con vencimiento a 30 minutos.
4. Responder `200` con el token bearer una sola vez y `expires_at`. Para email inexistente o contraseña incorrecta responder el mismo `401` y mensaje.
5. Contar como fallos los intentos de login inválidos; limitar a cinco por IP en una ventana móvil de 15 minutos. Después del quinto fallo, intentos posteriores desde esa IP responden `429` con `Retry-After`. No bloquear cuentas.

El limitador de este primer incremento es en memoria para el proceso local único, usa una cola de timestamps por IP protegida con `threading.Lock` y no depende de librerías adicionales. No se inicia el servidor con múltiples workers. Un despliegue multi-proceso necesita un limitador compartido, fuera de este alcance.

### Logout y perfil

- `POST /api/v1/auth/logout` exige bearer token válido y marca la sesión actual como revocada; responde `204`.
- `GET /api/v1/me` exige bearer token válido y devuelve sólo `{id, email, role}` del usuario asociado a la sesión.
- Token ausente, inválido, vencido o revocado responde `401`.
- Las consultas reciben el usuario desde la sesión autenticada; no aceptan `user_id` del request.

## Persistencia y transacciones

- Tablas del incremento: `users`, `portfolios` y `sessions`, conforme a `docs/modelo-datos-mvp.md`.
- Yoyo administra migraciones SQL versionadas, con upgrade y rollback por revisión; SQLAlchemy ORM no se usa.
- El pool `ConnectionPool` de Psycopg vive durante el lifespan de FastAPI y se cierra al apagar la aplicación.
- Registro usa una transacción para usuario y cartera. Login crea la sesión en una transacción. Logout actualiza la sesión bajo transacción.
- Si PostgreSQL no está disponible al iniciar, el arranque falla con un error claro; no se aceptan requests sin persistencia.
- Todas las consultas usan parámetros de Psycopg; no concatenar datos de usuario en SQL.

## Errores y exposición

- `201`: registro completado.
- `200`: login completado y sesión emitida.
- `204`: sesión cerrada.
- `401`: token ausente/inválido/vencido/revocado o credenciales incorrectas con mensaje genérico.
- `409`: email ya registrado.
- `422`: JSON, email o contraseña inválidos.
- `429`: límite de intentos de login alcanzado, con `Retry-After`.
- Las respuestas no incluyen contraseña, hash, token almacenado, SQL, stack trace ni información privada de otros usuarios.
- Los logs nunca contienen password, header `Authorization` ni token.

## Pruebas y criterios de aceptación

1. Alta válida crea un `USER` y una cartera exactamente una vez; un segundo alta con el mismo email responde `409`.
2. El hash almacenado es Argon2id y no coincide con la contraseña enviada; contraseñas fuera de 12–128 caracteres responden `422`.
3. Login correcto crea sesión, devuelve bearer token y vencimiento; token plano no se guarda en la tabla.
4. Login con email desconocido y contraseña incorrecta produce mismo `401` y mensaje.
5. Tras cinco fallos desde una IP dentro de 15 minutos, el siguiente intento recibe `429` y `Retry-After`; no hay bloqueo por cuenta.
6. `GET /api/v1/me` funciona con sesión válida y no admite seleccionar otro usuario.
7. Logout revoca sólo la sesión presentada; el token deja de autorizar `/me`.
8. Tokens inválidos, expirados o revocados no autorizan ninguna ruta protegida.
9. Los tests de integración ejecutan migraciones y usan exclusivamente `cartera_test` y datos ficticios.
10. El pool se abre en startup y cierra en shutdown; un DB no disponible impide el startup.

## Fuentes técnicas consultadas

- [FastAPI: testing y lifespan](https://fastapi.tiangolo.com/advanced/testing-events/) — administrar recursos compartidos del ciclo de vida y probarlo con `TestClient` como context manager.
- [Psycopg 3: pool](https://www.psycopg.org/psycopg3/docs/advanced/pool.html) — el context manager de conexión confirma al salir correctamente y hace rollback ante excepción.
- [Yoyo: migraciones SQL](https://ollycope.com/software/yoyo/latest/) — archivos SQL versionados, rollback y backend `postgresql+psycopg`.
- [Docker Compose: healthcheck](https://docs.docker.com/reference/compose-file/services/#healthcheck) — `test`, `interval`, `timeout`, `retries` y `start_period` para comprobar readiness.
- [PostgreSQL 17: pg_isready](https://www.postgresql.org/docs/17/app-pg-isready.html) — comprobar que el servidor acepta conexiones.
- [FastAPI: hashing Argon2](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) — `pwdlib` con Argon2 recomendado; este diseño usa el hash de contraseñas documentado y sesiones opacas revocables.

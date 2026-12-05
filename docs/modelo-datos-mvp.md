# Modelo de datos del MVP

Base objetivo: PostgreSQL. Los importes, cantidades y precios se representan con `numeric`, no con tipos binarios de punto flotante. La cotización actual se obtiene de la fila más reciente del historial de cotizaciones.

## Diagrama entidad-relación

```mermaid
erDiagram
    USERS ||--|| PORTFOLIOS : owns
    USERS ||--o{ SESSIONS : holds
    USERS ||--o{ ASSET_QUOTES : creates
    ASSETS ||--o{ ASSET_QUOTES : priced_by
    PORTFOLIOS ||--o{ OPERATIONS : records
    ASSETS ||--o{ OPERATIONS : traded_as
    OPERATIONS o|--o| OPERATIONS : reverses

    USERS {
        uuid id PK
        text email UK
        text password_hash
        text role
        timestamptz created_at
    }
    SESSIONS {
        uuid id PK
        uuid user_id FK
        bytea token_digest UK
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz created_at
    }
    PORTFOLIOS {
        uuid id PK
        uuid user_id FK_UK
        timestamptz created_at
    }
    ASSETS {
        uuid id PK
        text symbol UK
        text asset_type
        char currency
        timestamptz created_at
    }
    ASSET_QUOTES {
        uuid id PK
        uuid asset_id FK
        uuid created_by_user_id FK
        numeric price
        timestamptz created_at
    }
    OPERATIONS {
        uuid id PK
        uuid portfolio_id FK
        uuid asset_id FK
        text side
        numeric quantity
        numeric unit_price
        uuid reverses_operation_id FK_UK
        timestamptz occurred_at
    }
```

## Tablas y restricciones

### `users`

| Columna | Tipo | Restricción / significado |
| --- | --- | --- |
| `id` | `uuid` | Clave primaria generada por la aplicación. |
| `email` | `text` | Único después de normalizar a minúsculas y quitar espacios en la aplicación. |
| `password_hash` | `text` | Hash adaptativo; nunca contraseña en claro. |
| `role` | `text` | `CHECK (role IN ('USER', 'ADMIN'))`; el registro público siempre crea `USER`. |
| `created_at` | `timestamptz` | Instante de creación, asignado por el servidor. |

### `portfolios`

`id uuid PRIMARY KEY`, `user_id uuid NOT NULL UNIQUE REFERENCES users(id)`, `created_at timestamptz NOT NULL`. La unicidad de `user_id` expresa una cartera por usuario. El usuario de la cartera se obtiene mediante `user_id`; no se acepta un `user_id` del cliente para determinar propiedad.

### `sessions`

Sesiones revocables para clientes REST autenticados mediante bearer token opaco.

| Columna | Tipo | Restricción / significado |
| --- | --- | --- |
| `id` | `uuid` | Clave primaria. |
| `user_id` | `uuid` | `NOT NULL REFERENCES users(id)`. |
| `token_digest` | `bytea` | `NOT NULL UNIQUE`; SHA-256 del token aleatorio, nunca el token bearer original. |
| `expires_at` | `timestamptz` | Vencimiento de la sesión, fijado a 30 minutos desde el login. |
| `revoked_at` | `timestamptz NULL` | No nulo cuando el usuario cierra sesión o se revoca la sesión. |
| `created_at` | `timestamptz` | Instante de login asignado por el servidor. |

La autenticación verifica que el digest exista y que la sesión no esté vencida ni revocada, y obtiene usuario/rol desde la relación. El endpoint de logout marca `revoked_at`; no se implementan refresh tokens en el MVP.

### `assets`

| Columna | Tipo | Restricción / significado |
| --- | --- | --- |
| `id` | `uuid` | Clave primaria. |
| `symbol` | `text` | Único, no vacío y normalizado en mayúsculas. El catálogo es ficticio. |
| `asset_type` | `text` | `CHECK (asset_type IN ('STOCK', 'BOND'))`. |
| `currency` | `char(3)` | `CHECK (currency IN ('ARS', 'USD'))`; moneda fija del activo. |
| `created_at` | `timestamptz` | Instante de alta del dato ficticio. |

### `asset_quotes`

Historial append-only de cotizaciones simuladas. Insertar una fila nueva cambia la cotización vigente sin modificar la operación anterior ni perder el valor previo.

| Columna | Tipo | Restricción / significado |
| --- | --- | --- |
| `id` | `uuid` | Clave primaria; desempate estable si dos filas comparten timestamp. |
| `asset_id` | `uuid` | `NOT NULL REFERENCES assets(id)`. |
| `created_by_user_id` | `uuid NULL` | `REFERENCES users(id)`; `NULL` reservado a datos iniciales cargados por seed, si los hubiera. Las actualizaciones de runtime guardan el administrador. |
| `price` | `numeric(24, 8)` | `CHECK (price > 0)`. |
| `created_at` | `timestamptz` | Instante asignado por el servidor; una fila no se actualiza ni elimina. |

La cotización vigente de un activo es la primera fila ordenada por `created_at DESC, id DESC`. Índice: `(asset_id, created_at DESC, id DESC)`.

### `operations`

| Columna | Tipo | Restricción / significado |
| --- | --- | --- |
| `id` | `uuid` | Clave primaria. |
| `portfolio_id` | `uuid` | `NOT NULL REFERENCES portfolios(id)`. |
| `asset_id` | `uuid` | `NOT NULL REFERENCES assets(id)`. |
| `side` | `text` | `CHECK (side IN ('BUY', 'SELL'))`; la reversa utiliza el lado opuesto al original. |
| `quantity` | `numeric(24, 8)` | `CHECK (quantity > 0)`; precisión decimal de hasta 8 posiciones. |
| `unit_price` | `numeric(24, 8)` | `CHECK (unit_price > 0)`; precio de ejecución inmutable. |
| `reverses_operation_id` | `uuid NULL` | `UNIQUE REFERENCES operations(id)`; identifica como máximo una reversa por operación original. |
| `occurred_at` | `timestamptz` | Momento de registro asignado por el servidor. |

Una operación con `reverses_operation_id IS NULL` es original. Una operación compensatoria lleva el identificador del original, pertenece a la misma cartera y activo, usa igual cantidad y precio, y tiene el lado opuesto. El servicio sólo permite reversar operaciones originales y comprueba la tenencia resultante; una reversa no es reversible. No se exponen operaciones para modificación o borrado.

Índices de acceso:

- `(portfolio_id, occurred_at DESC, id DESC)` para el historial ordenado.
- `(portfolio_id, asset_id)` para sumar las operaciones que forman la tenencia.
- Índice único de `reverses_operation_id` para hacer atómica la regla de una sola reversa.

## Cálculos

- Efecto en unidades: `BUY` suma `quantity`; `SELL` resta `quantity`. Una reversa usa el lado contrario y la misma cantidad, de forma que compensa el evento al que referencia.
- Tenencia: suma firmada de todas las operaciones del activo de la cartera. No se almacena un saldo duplicado.
- Valor actual: tenencia por la última cotización ficticia del activo.
- Totales: sumar valores exactos por moneda y redondear el resultado mostrado a dos decimales. No se mezclan ARS y USD.
- `numeric(24, 8)` deja 16 dígitos enteros y 8 decimales para cantidad/precio. La API debe transportar esos valores como cadenas decimales para no pasar por un `float` binario; los totales presentados en moneda se redondean a 2 decimales.

## Atomicidad e integridad

La escritura de una venta o reversa y la comprobación de tenencia se realizan en una transacción. La documentación de seguridad detalla la serialización concurrente requerida. Las restricciones `CHECK`, `UNIQUE` y `FOREIGN KEY` son última defensa de integridad; las reglas que dependen de sumar el historial también se validan en la capa de aplicación dentro de la transacción.

## Fuentes PostgreSQL

- [Tipos numéricos PostgreSQL 17](https://www.postgresql.org/docs/17/datatype-numeric.html): `numeric` exacto y escala declarada.
- [Restricciones PostgreSQL 17](https://www.postgresql.org/docs/17/ddl-constraints.html): `CHECK`, `UNIQUE` y claves foráneas.
- [Bloqueos explícitos PostgreSQL 17](https://www.postgresql.org/docs/17/explicit-locking.html): coordinación de escritores concurrentes.

# Contrato REST propuesto del MVP

Este contrato describe recursos y permisos, independiente de una interfaz frontend. Los ejemplos usan valores ficticios. Base URL local propuesta: `/api/v1`.

## Convenciones

- JSON en requests y responses.
- Identificadores UUID serializados como cadenas.
- Timestamps ISO 8601 con zona horaria UTC.
- Cantidades, precios y valores financieros se envían como cadenas decimales para conservar precisión; no se envían como números binarios de punto flotante.
- Los endpoints de cartera derivan el usuario de la sesión bearer; no aceptan `user_id` para seleccionar propietario.
- Listados se ordenan por `occurred_at DESC, id DESC` y usan cursor opaco más un límite acotado.

## Autenticación y perfil

| Método | Ruta | Acceso | Resultado |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Público | `201 Created`; crea usuario con rol `USER` y su cartera. |
| `POST` | `/api/v1/auth/login` | Público | `200 OK`; crea una sesión bearer opaca con vencimiento a 30 minutos. |
| `POST` | `/api/v1/auth/logout` | Usuario autenticado | `204 No Content`; revoca la sesión actual. |
| `GET` | `/api/v1/me` | Usuario autenticado | `200 OK`; devuelve identidad y rol actuales, nunca hash o token. |

Registro devuelve `201 Created` con `{"id":"<uuid>","email":"ana@example.test","role":"USER"}`. `GET /api/v1/me` devuelve el mismo formato. Login y logout devuelven los formatos descritos arriba.

Registro:

```json
{
  "email": "ana@example.test",
  "password": "Ejemplo-No-Usar-Real-123!"
}
```

El alta crea usuario y cartera en una única transacción. No admite rol en el request. El alta administrativa ocurre fuera del API público.

Login:

```json
{
  "email": "ana@example.test",
  "password": "Ejemplo-No-Usar-Real-123!"
}
```

Respuesta:

```json
{
  "access_token": "token-opaco-ficticio",
  "token_type": "bearer",
  "expires_at": "2026-12-05T18:30:00Z"
}
```

Las solicitudes autenticadas usan `Authorization: Bearer <access_token>`. El servidor almacena sólo el digest del token y busca en cada request una sesión no vencida ni revocada.

## Catálogo de activos

| Método | Ruta | Acceso | Resultado |
| --- | --- | --- | --- |
| `GET` | `/api/v1/assets` | Usuario autenticado | `200 OK`; catálogo ficticio con tipo, moneda y cotización vigente. |

La respuesta del catálogo es `{ "items": [<asset>, ...] }`, usando los campos del ejemplo siguiente.

Ejemplo de elemento:

```json
{
  "id": "68c78b18-36e8-46a6-9fc3-43dcc7d2ca18",
  "symbol": "ACME",
  "asset_type": "STOCK",
  "currency": "USD",
  "latest_quote": "125.50000000",
  "quote_updated_at": "2026-12-05T18:00:00Z"
}
```

El catálogo inicial tiene al menos una cotización positiva por instrumento para permitir la valuación.

## Cartera y operaciones

| Método | Ruta | Acceso | Resultado |
| --- | --- | --- | --- |
| `GET` | `/api/v1/me/portfolio` | Usuario autenticado | `200 OK`; tenencias actuales y valuación agrupada por moneda. |
| `GET` | `/api/v1/me/operations?limit=50&cursor=...` | Usuario autenticado | `200 OK`; historial propio paginado. `cursor` es opcional. |
| `POST` | `/api/v1/me/operations` | Usuario autenticado | `201 Created`; registra compra o venta válida. |
| `POST` | `/api/v1/me/operations/{operation_id}/reversal` | Usuario autenticado | `201 Created`; agrega reversa vinculada al original. |

Una operación creada devuelve `201 Created` con `id`, `asset_id`, `side`, `quantity`, `unit_price`, `occurred_at` y `reverses_operation_id` (nulo para original). La respuesta se limita a la operación del usuario autenticado.

Crear operación:

```json
{
  "asset_id": "68c78b18-36e8-46a6-9fc3-43dcc7d2ca18",
  "side": "BUY",
  "quantity": "3.25000000",
  "unit_price": "124.75000000"
}
```

La API toma la fecha de registro del servidor; no acepta `portfolio_id`, `user_id`, moneda ni `occurred_at` del cliente. Para `SELL`, el servicio verifica y registra bajo la misma transacción que la tenencia no resulte negativa.

Cartera:

```json
{
  "positions": [
    {
      "asset_id": "68c78b18-36e8-46a6-9fc3-43dcc7d2ca18",
      "symbol": "ACME",
      "asset_type": "STOCK",
      "currency": "USD",
      "quantity": "3.25000000",
      "latest_quote": "125.50000000",
      "market_value": "408.87500000"
    }
  ],
  "totals": [
    { "currency": "USD", "market_value": "408.88" }
  ]
}
```

El total se redondea a dos decimales después de sumar los valores de la moneda; no se calcula conversión cambiaria.

Una reversa no acepta un body: la API obtiene cantidad, activo, cartera, precio y lado opuesto del original. Sólo puede revertirse una operación original una vez. Si la reversa dejaría tenencia negativa, se rechaza sin insertar.

Respuesta de página de operaciones:

```json
{
  "items": [],
  "next_cursor": null
}
```

`limit` por defecto es 50 y el máximo es 100. El cursor representa la tupla de orden (fecha de registro, UUID) para mantener orden estable.

## Administración de cotizaciones

| Método | Ruta | Acceso | Resultado |
| --- | --- | --- | --- |
| `POST` | `/api/v1/admin/assets/{asset_id}/quotes` | Rol `ADMIN` | `201 Created`; agrega nueva cotización vigente e inmutable. |

Request:

```json
{
  "price": "126.00000000"
}
```

La moneda se toma del activo y no puede cambiarse en el endpoint. La operación guarda el administrador autenticado y la hora del servidor.

## Errores

Todos los errores usan el mismo envelope:

```json
{
  "error": {
    "code": "insufficient_position",
    "message": "La venta excede la tenencia disponible."
  }
}
```

| HTTP | Casos | Regla de exposición |
| --- | --- | --- |
| `401` | Sesión ausente, inválida, revocada o vencida; credenciales incorrectas. | Login responde el mismo código y mensaje para email inexistente o contraseña incorrecta. |
| `403` | Usuario autenticado intenta una función administrativa. | No revelar información adicional. |
| `404` | Activo/recurso inexistente o cartera ajena. | Un identificador ajeno no permite distinguir existencia de propiedad. |
| `409` | Email ya registrado, venta excede tenencia, operación ya revertida o reversa produciría saldo negativo. | No se persiste ningún cambio. |
| `422` | JSON malformado o campos inválidos por tipo, formato, valor o regla de moneda. | Se pueden identificar campos inválidos sin incluir datos sensibles. |
| `429` | Se excede el límite de intentos de autenticación. | Incluir `Retry-After` cuando aplique; no confirmar si el usuario existe. |

## Decisiones pendientes de revisión

Rutas, nombres y envelope son propuesta técnica para revisar antes de implementar. La documentación final de autenticación, límite de login y paginación debe coincidir con la arquitectura y seguridad aprobadas.

# Seguridad y pruebas del MVP

Este documento fija el diseño de seguridad y una estrategia de pruebas que demuestra los criterios de aceptación del [MVP](superpowers/specs/2026-12-05-cartera-mvp-design.md). No se incorporan credenciales ni datos financieros reales.

## Autenticación

- Las contraseñas se almacenan con Argon2id mediante la función recomendada por `pwdlib`; nunca se persisten ni registran en claro.
- Login responde el mismo `401` y mensaje para un email inexistente o una contraseña incorrecta. Para un usuario inexistente, la verificación ejecuta un hash ficticio para reducir diferencias temporales evidentes. El registro duplicado responde `409` sin datos de la cuenta existente.
- Al iniciar sesión, el servidor crea un bearer token opaco de alta entropía. Devuelve el token sólo una vez y guarda en `sessions` únicamente su SHA-256, asociado al usuario y a un vencimiento de 30 minutos.
- Cada request autenticado verifica el digest, la expiración y la revocación de la sesión; el rol se consulta desde el usuario persistido y no se toma del token ni del request.
- `POST /api/v1/auth/logout` marca la sesión vigente como revocada. No hay refresh tokens: al vencer, el usuario vuelve a iniciar sesión.
- En cualquier entorno no local se exige HTTPS. Tokens y contraseñas no se escriben en logs, trazas ni mensajes de error.

## Autorización y protección de datos

- Cada consulta y mutación de cartera parte del ID de usuario autenticado y filtra por su cartera en la consulta SQL; no se toma ownership del body, query string ni un ID de usuario suministrado por el cliente.
- Un recurso de cartera ajena responde `404`, igual que un recurso inexistente, para no confirmar su existencia.
- El registro crea siempre rol `USER`. Un administrador se crea o promueve mediante un procedimiento operativo fuera del API; no existe endpoint público para asignar roles.
- La escritura de cotizaciones exige rol `ADMIN`, y el registro de cada nueva cotización guarda el administrador que la creó.
- El SQL se parametriza; los nombres de columnas, ordenamientos y filtros no se concatenan desde entrada sin allowlist.
- Los errores usan el envelope definido en el contrato REST. No exponen stack trace, consultas SQL, contraseñas, tokens, secretos ni datos de otra cuenta.
- Los logs excluyen `Authorization`, contraseñas y bodies completos de login. Para diagnóstico pueden guardar ruta, código HTTP, tiempo de respuesta e ID de request; los identificadores personales se minimizan.

## Validación y abuso de login

- La capa HTTP valida tipos, límites de longitud, UUID, lado `BUY/SELL`, activo existente, moneda heredada del activo, cantidad/precio decimales positivos y precio de cotización positivo.
- El servicio repite las validaciones de dominio antes de guardar; la validación HTTP no reemplaza las restricciones de base de datos.
- Aplicar límite de cinco intentos de login fallidos por IP en una ventana de 15 minutos y responder `429` con `Retry-After`. No bloquear la cuenta por fallos, para evitar que un tercero cause una denegación de servicio.
- En la ejecución local de un solo proceso, el límite puede implementarse en memoria. En despliegues con más de un proceso debe usarse un componente compartido (por ejemplo, proxy/gateway); un contador separado por proceso no satisface la regla.
- Los emails duplicados en registro responden `409`; el mensaje no incluye datos de la cuenta existente.

## Integridad de operaciones y concurrencia

Compras, ventas y reversas se hacen en una transacción PostgreSQL:

1. Resolver el usuario de la sesión y su cartera.
2. Bajo el nivel de aislamiento `READ COMMITTED`, bloquear la fila de `portfolios` correspondiente con `SELECT ... FOR UPDATE`.
3. Leer y sumar las operaciones del activo dentro de la transacción.
4. Verificar que el nuevo efecto no deje una tenencia negativa y que la operación original, si es reversa, no haya sido revertida.
5. Insertar la operación; para reversas, copiar activo/cantidad/precio y aplicar lado opuesto.
6. Confirmar la transacción; ante error o conflicto, hacer rollback completo.

El bloqueo de la cartera serializa escrituras de un mismo usuario sin bloquear las carteras de otros usuarios. Una restricción `UNIQUE` sobre `reverses_operation_id` protege además contra dos intentos concurrentes de reversar el mismo registro. El error de constraint se traduce a `409`, sin exponer SQL.

El bloqueo de una fila de cartera existente evita depender de bloquear operaciones agregadas, que pueden no tener una fila que represente el saldo aún. La consulta que suma operaciones se ejecuta después de obtener el bloqueo; con `READ COMMITTED`, ve las operaciones confirmadas por la transacción previa que liberó el bloqueo. Las consultas de lectura ordinarias no toman ese bloqueo.

## Pruebas

Las pruebas usan bases y cotizaciones ficticias. El conjunto se organiza alrededor de los criterios de aceptación, no de la implementación interna.

### Unitarias

- Validar cantidades/precios positivos, monedas del activo, cálculo de suma firmada y valor por moneda.
- Verificar reglas de reversa: sólo original, una única reversa y reversa rechazada cuando dejaría tenencia negativa.
- Verificar que la valuación redondea el total monetario a dos decimales sólo después de sumar valores del mismo activo/moneda.

### Integración con PostgreSQL

- Registro crea usuario y cartera atómicamente; el hash persistido no coincide con la contraseña de prueba.
- Login correcto crea sesión; token inválido, expirado o revocado no autentica; logout revoca el token usado.
- Dos usuarios no pueden leer ni modificar carteras u operaciones entre sí, incluso probando UUID ajenos.
- Usuario `USER` recibe `403` al actualizar cotización; `ADMIN` puede insertar una nueva versión y el catálogo devuelve la más reciente.
- Una cotización nueva modifica el valor actual de cartera pero no el precio de ejecución histórico.
- Compra y venta válidas cambian tenencia; venta excesiva se rechaza y no agrega filas.
- Dos ventas concurrentes que juntas exceden la tenencia se serializan: como máximo se confirma la cantidad que mantiene saldo no negativo.
- Una reversa compensa su original, conserva una fila vinculada y un segundo intento recibe `409` sin segunda fila.
- Una operación inválida o request sin autorización deja la base sin cambios parciales.
- Login repetido desde la misma IP alcanza `429` en el límite; respuesta de credenciales inválidas no diferencia email existente de inexistente.

## Trazabilidad de criterios de aceptación

| Criterio MVP | Diseño relacionado | Verificación |
| --- | --- | --- |
| 1. Registro, login y contraseñas protegidas | [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md), esta sección de autenticación | Registro/login y hash persistido. |
| 2. Compras y ventas válidas de acciones/bonos en ARS/USD | [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md) | Casos de compra/venta con instrumentos de ambas monedas. |
| 3. Tenencias desde historial y no negativas | [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md) | Agregación de operaciones y efectos de reversa. |
| 4. Rechazo íntegro de venta excesiva | [API](api-rest-mvp.md), integridad/concurrencia arriba | Venta excesiva no inserta filas. |
| 5. Aislamiento entre usuarios | Autorización arriba, [API](api-rest-mvp.md) | Intentos con UUID de otra cuenta devuelven `404`. |
| 6. Cotizaciones sólo modificables por administración | Autorización arriba, [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md) | `USER` recibe `403`; `ADMIN` inserta una cotización. |
| 7. Nueva cotización no modifica ejecuciones históricas | [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md) | Comparar cotización/valuación nueva con operación histórica. |
| 8. Valuación por moneda sin conversión | [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md) | Totales ARS y USD separados; sin total combinado. |
| 9. Reversa única, vinculada y no negativa | [Modelo](modelo-datos-mvp.md), [API](api-rest-mvp.md) | Reversa correcta, duplicada y bloqueada por saldo negativo. |
| 10. Errores sin exposición ni escrituras parciales | [Contrato de errores](api-rest-mvp.md), atomicidad arriba | Request inválido/no autorizado y rollback de venta. |
| 11. Sólo datos ficticios | [Catálogo](api-rest-mvp.md), [Modelo](modelo-datos-mvp.md) | Fixtures de prueba contienen únicamente identificadores y valores ficticios. |

## Fuentes consultadas

- [FastAPI: OAuth2 y JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/): muestra `pwdlib` con Argon2 recomendado para hash de contraseñas. El MVP adopta el hashing indicado, pero prefiere sesiones opacas revocables a JWT para hacer efectivo el logout.
- [PostgreSQL 17: bloqueos explícitos](https://www.postgresql.org/docs/17/explicit-locking.html): los bloqueos de fila coordinan escritores concurrentes y se liberan al finalizar la transacción.
- [PostgreSQL 17: nivel READ COMMITTED](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-READ-COMMITTED): cada sentencia ve los cambios confirmados antes de empezar, incluidos commits mientras una transacción esperaba un bloqueo.
- [PostgreSQL 17: consistencia a nivel de aplicación](https://www.postgresql.org/docs/17/applevel-consistency.html): uso de bloqueos explícitos para proteger invariantes frente a escrituras simultáneas.

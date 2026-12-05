# Arquitectura propuesta del MVP

## Resumen

API REST en Python con **FastAPI** y PostgreSQL. FastAPI es la propuesta recomendada frente a Flask para este portfolio porque aporta validación basada en anotaciones de tipos, dependencias para composición de servicios y documentación OpenAPI interactiva. Flask sigue siendo una alternativa válida, más minimalista y flexible, pero requiere seleccionar extensiones para cubrir validación y documentación de API.

La implementación se mantendrá como un monolito modular pequeño: una aplicación desplegable, con límites claros entre HTTP, casos de uso y persistencia. No se propone microservicios.

## Componentes y responsabilidades

```mermaid
flowchart LR
    Client[Cliente REST] --> API[FastAPI: rutas, validación y OpenAPI]
    API --> Auth[Autenticación y autorización]
    API --> App[Servicios de aplicación]
    App --> Repo[Consultas y transacciones SQL]
    Repo --> DB[(PostgreSQL)]
    App --> Quotes[Servicio de cotizaciones ficticias]
    Quotes --> Repo
```

- **Capa HTTP:** valida forma y tipos de las solicitudes, exige identidad y permisos, traduce resultados y errores a respuestas HTTP. No implementa reglas financieras.
- **Servicios de aplicación:** aplican reglas de compras, ventas, reversas, propiedad de cartera y actualización administrativa de cotizaciones.
- **Persistencia:** ejecuta SQL parametrizado y mantiene cada operación financiera dentro de una transacción PostgreSQL.
- **PostgreSQL:** conserva usuarios, carteras, activos, historial de cotizaciones y operaciones.
- **Cotizaciones ficticias:** catálogo local sin llamadas a internet. La carga inicial usa datos de ejemplo; una solicitud administrativa agrega una nueva cotización vigente.

## Flujo de una operación

1. FastAPI valida el request y obtiene la identidad autenticada.
2. La capa HTTP invoca el servicio de aplicación con la identidad, el activo y los datos de operación.
3. El servicio confirma la propiedad de la cartera, valida activo/moneda/cantidad/precio y calcula la tenencia relevante.
4. La persistencia serializa la comprobación de tenencia y la inserción en una transacción para que ventas concurrentes no creen una posición negativa.
5. Si todas las validaciones se cumplen, confirma la transacción; si alguna falla, revierte la transacción completa.
6. La respuesta contiene la operación creada. Las consultas posteriores agregan el historial para obtener la tenencia y consultan la cotización más reciente para la valuación.

## Stack propuesto

| Área | Propuesta | Motivo |
| --- | --- | --- |
| Lenguaje | Python | Requisito del portfolio y experiencia del postulante. |
| API | FastAPI | Validación tipada, dependencias y OpenAPI integradas, alineadas con una API REST. |
| Base relacional | PostgreSQL | Transacciones, claves foráneas, restricciones, tipos decimales exactos y bloqueos de filas. |
| Persistencia | SQL parametrizado detrás de un módulo de repositorios pequeño | Mantiene visibles las consultas SQL y evita añadir un ORM antes de necesitarlo. |
| Datos de mercado | Cotizaciones ficticias cargadas en el catálogo | Sin proveedor, secreto ni dato real externo. |

La interfaz de persistencia debe poder reemplazarse sin modificar las rutas HTTP. No se introduce una capa de repositorios genérica: cada consulta debe responder a un caso real del dominio.

## Flask como alternativa

La documentación oficial de Flask lo describe como un núcleo simple y extensible; la integración con base de datos y validación se incorpora mediante extensiones. Esa flexibilidad es útil si se quiere elegir cada pieza, pero aumenta las decisiones de dependencias y convenciones que este MVP tendría que mantener. FastAPI cubre directamente necesidades centrales de API —validación y documentación OpenAPI— y permite enfocar el trabajo en SQL y reglas de negocio. Por eso se recomienda FastAPI; la recomendación no implica que Flask no pueda cumplir los requisitos.

## Decisiones diferidas

- Versión exacta de Python y de cada paquete, a fijar al preparar el entorno de implementación.
- Driver PostgreSQL y estrategia de pool de conexiones.
- Formato exacto de validación del bearer token en dependencias FastAPI.
- Configuración de despliegue y servicio de base de datos.

## Fuentes

- [FastAPI: features](https://fastapi.tiangolo.com/features/): validación a partir de tipos, sistema de dependencias y documentación OpenAPI interactiva.
- [Flask: diseño](https://flask.palletsprojects.com/en/stable/design/): núcleo mínimo y capacidades agregadas mediante extensiones.
- [PostgreSQL 17: tipos numéricos](https://www.postgresql.org/docs/17/datatype-numeric.html): `numeric` permite almacenar valores decimales exactos.
- [PostgreSQL 17: bloqueos de filas](https://www.postgresql.org/docs/17/explicit-locking.html): los bloqueos de fila coordinan transacciones que escriben sobre los mismos datos.

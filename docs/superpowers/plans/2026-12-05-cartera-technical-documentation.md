# Cartera de Inversiones Technical Documentation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Documentar una propuesta técnica coherente para implementar el MVP de cartera antes de escribir código.

**Architecture:** Documentación en cuatro piezas relacionadas: arquitectura y decisiones, modelo relacional, contrato REST y seguridad/pruebas. La propuesta parte de Python, evalúa FastAPI frente a Flask y recomienda FastAPI para la API REST; PostgreSQL es el motor relacional objetivo. Las decisiones se dejan explícitas para revisión antes de implementar.

**Tech Stack:** Markdown; Python; FastAPI como framework propuesto; PostgreSQL como base de datos propuesta. No se incorporan dependencias ni código en esta etapa.

## Global Constraints

- «Una cartera por usuario, aislada del resto de las cuentas.»
- «Instrumentos financieros ficticios de tipo acción o bono, denominados en ARS o USD.»
- «El MVP no convierte ARS a USD ni USD a ARS.»
- «Una operación registrada no se edita ni se elimina.»
- «La asignación del rol administrativo se realiza fuera del registro público.»
- «Compras, ventas y reversas se procesan atómicamente para evitar registros parciales o tenencias inválidas.»
- No implementar endpoints ni añadir código, frameworks o dependencias durante esta fase.
- Mantener datos, cotizaciones y ejemplos ficticios; no incluir credenciales ni datos reales.

---

## File Structure

- `docs/arquitectura-mvp.md` — componentes, límites, flujo de datos, evaluación FastAPI/Flask y decisiones de operación local.
- `docs/modelo-datos-mvp.md` — entidades, relaciones, columnas, restricciones e índices de PostgreSQL.
- `docs/api-rest-mvp.md` — recursos HTTP, permisos, payloads, respuestas, errores y paginación del historial.
- `docs/seguridad-y-pruebas-mvp.md` — autenticación, autorización, integridad concurrente, amenazas principales y estrategia de pruebas.
- `README.md` — índice de documentos técnicos.

## Task 1: Documentar arquitectura y decisiones de plataforma

**Files:**
- Create: `docs/arquitectura-mvp.md`

- [ ] Documentar los límites entre API, persistencia PostgreSQL y fuente de cotizaciones ficticias, y mostrar el recorrido de registro de operación hasta el cálculo de tenencia y valuación.
- [ ] Comparar FastAPI y Flask para este caso usando las fuentes oficiales: FastAPI documenta validación desde tipos, dependencias y OpenAPI generado; Flask mantiene un núcleo mínimo y deriva validación y capacidades REST a extensiones.
- [ ] Recomendar FastAPI por ser una API REST tipada con validación y documentación OpenAPI integradas; indicar que Flask sigue siendo alternativa válida pero exigiría elegir más extensiones.
- [ ] Documentar PostgreSQL como almacén relacional del proyecto y explicar por qué las reglas de integridad, transacciones y relaciones del dominio encajan con él.
- [ ] Delimitar responsabilidades: rutas HTTP traducen requests, capa de aplicación aplica reglas, persistencia gestiona transacciones y consultas; no introducir una capa adicional sin responsabilidad concreta.
- [ ] Indicar que cotizaciones son datos ficticios y se actualizan mediante operación administrativa, sin conectores de mercado.

Fuentes consultadas:
- FastAPI: https://fastapi.tiangolo.com/features/
- Flask: https://flask.palletsprojects.com/en/stable/design/

## Task 2: Definir el modelo relacional

**Files:**
- Create: `docs/modelo-datos-mvp.md`

- [ ] Dibujar un ERD Mermaid con las entidades usuario, activo, cotización y operación; cada usuario tiene una cartera lógica propia y las operaciones referencian activos.
- [ ] Especificar campos, tipos PostgreSQL, nullabilidad, claves primarias/foráneas y unicidad para usuarios, activos y operaciones.
- [ ] Representar el tipo de activo y moneda como valores restringidos a acción/bono y ARS/USD.
- [ ] Modelar compra/venta mediante un tipo de operación y la reversa como una operación compensatoria con referencia única a la operación original; impedir que una reversa refiera a otra reversa.
- [ ] Definir cómo la tenencia se obtiene agregando el efecto firmado de operaciones y reversas, sin guardar un saldo que pueda divergir del historial.
- [ ] Especificar restricciones para cantidad/precio positivos, cotización positiva, moneda coherente con el activo y registro append-only a nivel de comportamiento del servicio.
- [ ] Elegir y justificar precisión decimal para cantidades y precios; evitar tipos de punto flotante para valores financieros.
- [ ] Añadir índices para las consultas reales del MVP: historial por usuario/fecha, tenencias por usuario/activo y cotización vigente por activo.
- [ ] Documentar cómo una cotización actualizada conserva el historial de precios de ejecución de operaciones.

## Task 3: Especificar el contrato REST

**Files:**
- Create: `docs/api-rest-mvp.md`

- [ ] Definir una convención de versionado y JSON para el API.
- [ ] Describir endpoints para registro, inicio de sesión, perfil/cartera propia, catálogo y cotizaciones, historial/creación de operaciones, reversa y administración de cotizaciones.
- [ ] Para cada endpoint, especificar método, ruta, autenticación requerida, rol, datos de entrada, respuesta exitosa y errores esperables.
- [ ] Incluir ejemplos JSON ficticios para registrar una compra, una venta, consultar tenencias/valuación y actualizar una cotización como administrador.
- [ ] Definir que listados de operaciones tengan orden estable y paginación con límites explícitos.
- [ ] Describir que la operación de venta y su validación de saldo se confirman como una unidad; una operación rechazada no aparece en el historial.
- [ ] Especificar el endpoint de reversa para que reciba el identificador de la operación original y no permita modificar manualmente el activo, cantidad o precio compensatorio.
- [ ] Definir una respuesta de error consistente que no filtre si un recurso ajeno existe.

## Task 4: Documentar seguridad, concurrencia y pruebas

**Files:**
- Create: `docs/seguridad-y-pruebas-mvp.md`

- [ ] Decidir y documentar autenticación para el cliente REST, incluyendo almacenamiento/verificación de credenciales, expiración y revocación de sesión/token según el mecanismo elegido.
- [ ] Documentar autorización por usuario en cada consulta y mutación; usar identidad autenticada como fuente de ownership, nunca un `user_id` confiado desde el body.
- [ ] Documentar cómo se asignan administradores fuera del registro público y cómo se protege la actualización de cotizaciones.
- [ ] Enumerar mitigaciones verificables para acceso horizontal indebido, elevación de privilegios, fuerza bruta al login, inyección SQL, exposición en logs y datos de error.
- [ ] Definir el comportamiento ante dos ventas concurrentes que individualmente parecen válidas pero juntas superan la tenencia; la estrategia debe asegurar atomicidad y saldo nunca negativo en PostgreSQL.
- [ ] Crear una matriz de pruebas unitarias, integración y seguridad alineada con los 11 criterios de aceptación de `docs/superpowers/specs/2026-12-05-cartera-mvp-design.md`.
- [ ] Incluir casos de reversa duplicada, reversa de compra que dejaría saldo negativo, moneda inválida, precio no positivo, rol insuficiente y acceso a identificadores de otra cuenta.

## Task 5: Publicar el índice técnico y revisar consistencia

**Files:**
- Modify: `README.md`
- Review: `docs/superpowers/specs/2026-12-05-cartera-mvp-design.md`
- Review: `docs/arquitectura-mvp.md`
- Review: `docs/modelo-datos-mvp.md`
- Review: `docs/api-rest-mvp.md`
- Review: `docs/seguridad-y-pruebas-mvp.md`

- [ ] Añadir al README enlaces a los cuatro documentos técnicos.
- [ ] Comprobar que cada criterio de aceptación del MVP está cubierto por el modelo, el contrato API y al menos un caso de prueba.
- [ ] Comprobar que rutas, nombres de campos, relaciones, monedas, roles y respuestas de error coinciden entre los cuatro documentos.
- [ ] Comprobar que ninguna decisión del diseño técnico reintroduce cotizaciones reales, conversión de moneda, múltiples carteras, borrado/edición de operaciones, posiciones cortas o métricas de rentabilidad.
- [ ] Validar enlaces Markdown y sintaxis del diagrama Mermaid; no hay suite de software porque esta etapa sólo produce documentación.
- [ ] Presentar la documentación técnica terminada para revisión del usuario antes de iniciar la implementación.

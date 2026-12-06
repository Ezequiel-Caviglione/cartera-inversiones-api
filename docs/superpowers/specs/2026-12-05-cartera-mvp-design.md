# Diseño del MVP: API de cartera de inversiones

## Objetivo

Definir el alcance funcional y los requisitos de negocio y seguridad de una API backend para que usuarios registrados gestionen una cartera de inversiones ficticia. Esta especificación precede al diseño técnico: no selecciona framework, motor SQL, formato de autenticación ni rutas HTTP concretas.

## Enfoque documental

La documentación se elaborará por etapas. Este documento fija qué debe hacer el MVP y cómo se considera correcto. Una etapa posterior definirá el modelo relacional, los contratos de API, la autenticación técnica y la arquitectura, manteniendo estas reglas de negocio.

## Alcance funcional

- Registro e inicio de sesión de usuarios.
- Una cartera por usuario, aislada del resto de las cuentas.
- Instrumentos financieros ficticios de tipo acción o bono, denominados en ARS o USD.
- Registro de operaciones de compra y venta por activo.
- Cálculo de tenencias a partir del historial de operaciones.
- Cotización ficticia actual por instrumento, consultable por usuarios y modificable sólo por administración.
- Valuación de tenencias al último precio simulado, con totales separados por moneda.
- Corrección de operaciones mediante una operación de reversa, preservando el historial.

## Roles y acceso

### Usuario

- Puede registrarse e iniciar sesión.
- Puede consultar su cartera, sus operaciones, sus tenencias y la valuación correspondiente.
- Puede registrar compras y ventas dentro de las reglas de negocio.
- No puede consultar ni modificar información de otros usuarios.
- No puede actualizar cotizaciones ni asignarse permisos administrativos.

### Administrador

- Tiene los permisos de consulta necesarios para operar la administración de cotizaciones.
- Puede crear o actualizar cotizaciones ficticias de instrumentos.
- La asignación del rol administrativo se realiza fuera del registro público; ningún usuario puede elevar sus propios permisos.

## Reglas de negocio

1. Cada usuario tiene una única cartera.
2. Cada instrumento pertenece al catálogo ficticio y tiene tipo acción o bono, símbolo identificador y moneda ARS o USD.
3. La moneda de una operación coincide con la moneda definida para su instrumento.
4. Una compra o venta registra instrumento, cantidad positiva, precio unitario positivo y fecha de operación. El precio de ejecución queda asociado al registro histórico y no cambia al actualizar la cotización actual.
5. La tenencia de un instrumento se obtiene aplicando el efecto firmado de las operaciones y sus reversas. Una tenencia no puede quedar por debajo de cero.
6. Una venta que exceda la tenencia disponible se rechaza íntegramente y no produce cambios parciales.
7. Una operación registrada no se edita ni se elimina. Puede revertirse una sola vez con un registro compensatorio que referencia la operación original y conserva la trazabilidad; la reversa no puede revertirse.
8. La reversa se registra como un nuevo evento al momento de solicitarla, con el efecto opuesto y la misma cantidad y precio de ejecución del registro original. Sólo se acepta si el resultado no genera tenencias negativas; por ejemplo, para revertir una compra parcialmente vendida primero debe revertirse la venta que consumió esas unidades.
9. Cada instrumento tiene una cotización ficticia actual positiva expresada en la moneda del instrumento. La cotización puede cambiar por acción administrativa y no altera precios de operaciones previas.
10. La valuación actual de cada instrumento es la cantidad disponible multiplicada por su última cotización ficticia.
11. Los totales de valuación se agrupan por moneda. El MVP no convierte ARS a USD ni USD a ARS.
12. No se calculan comisiones, impuestos, costo promedio, rentabilidad ni ganancias/pérdidas realizadas o no realizadas.

## Requisitos de seguridad

- La autenticación es obligatoria para las operaciones de cartera.
- La autorización se aplica en cada solicitud y verifica la propiedad de los datos; conocer un identificador no concede acceso.
- Las funciones administrativas de cotizaciones requieren el rol administrativo.
- Las contraseñas no se almacenan en texto plano.
- Las entradas se validan antes de persistir datos: cantidades y precios deben ser positivos, los tipos de operación y activo deben ser válidos y las monedas deben coincidir.
- Compras, ventas y reversas se procesan atómicamente para evitar registros parciales o tenencias inválidas.
- Los errores no deben revelar credenciales, secretos ni datos de otra cuenta.
- El proyecto utiliza datos ficticios; no deben incorporarse datos reales personales o financieros.

## Fuera del alcance del MVP

- Cotizaciones reales, conexión a mercados, servicios externos o actualización automática de precios.
- Conversión cambiaria entre monedas.
- Múltiples carteras por usuario.
- Posiciones cortas o tenencias negativas.
- Edición o borrado de operaciones existentes.
- Comisiones, impuestos y cálculos de rendimiento o rentabilidad.
- Alta de administradores o gestión de roles desde la API pública.
- Definición de framework, motor de base de datos, esquema SQL, formato de tokens, rutas HTTP o despliegue.

## Criterios de aceptación

1. Un usuario puede registrarse e iniciar sesión; las credenciales no se guardan en texto plano.
2. Un usuario autenticado puede registrar compras y ventas válidas de acciones y bonos denominados en ARS o USD.
3. Las tenencias reflejan el historial de operaciones y no se vuelven negativas.
4. Una venta superior a la tenencia disponible se rechaza sin guardar una operación parcial.
5. Un usuario no puede acceder a la cartera, operaciones o tenencias de otra cuenta, incluso si conoce sus identificadores.
6. Un usuario normal no puede modificar cotizaciones ni asignarse el rol administrativo; un administrador sí puede actualizar cotizaciones.
7. Una cotización actualizada modifica la valuación visible, pero no cambia los precios de ejecución históricos.
8. La valuación se calcula por activo y se agrega separadamente por ARS y USD, sin conversión.
9. Una operación puede revertirse una sola vez; la reversa queda vinculada al original, no puede revertirse a su vez y no puede provocar una tenencia negativa.
10. Una solicitud inválida o no autorizada no expone información sensible ni deja cambios parciales.
11. Las pruebas usan únicamente datos ficticios.

## Decisiones técnicas diferidas

El diseño de tablas e índices, la estrategia de bloqueo/transacción para evitar ventas concurrentes que superen el saldo, la autenticación técnica, los esquemas de request/response, los códigos HTTP y la política de actualización de cotizaciones se definirán en el diseño técnico posterior. Ese diseño deberá garantizar las reglas de este documento.

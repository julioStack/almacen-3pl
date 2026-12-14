# Especificación de la API

La API está documentada en [el contrato de implementación](../contrato-trabajo.md) y genera su descripción OpenAPI al iniciar. El frontend usa peticiones relativas a `/api` a través de Nginx.

| Consumidor | Acceso y operaciones |
|---|---|
| Operador | Sesión de operador para ingresos, productos, pedidos, corte, empaque, citas, retiros, incidencias y factura. |
| Empresa cliente | Sesión para consultar inventario, pedidos, movimientos y documentos de la empresa. |
| Vendedor | Clave de integración por empresa y una referencia externa para cada orden. |
| n8n | Clave interna de automatización para ejecutar el corte y consultar o actualizar avisos. |
| Herramienta MCP | Sesión con el alcance del usuario que ejecuta las consultas. |

Las respuestas de error se envían con un detalle legible. Un cuerpo inválido devuelve 422, una sesión ausente o inválida devuelve 401 y los conflictos de reglas devuelven 409. La API comprueba el propietario de los datos antes de devolverlos o cambiarlos.

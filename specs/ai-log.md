# AI Development Log

**Dirección académica.** Julio Gudiño eligió el almacén 3PL en Panamá, definió el retiro por transportista contratado por el comprador y pidió ingresos, salidas, portal por cliente, facturación, Docker y n8n. Compartió la observación del profesor sobre agregar módulos, dashboard e informes. Las [palabras originales](../docs/aportes-de-julio.md) quedaron en Git.

**Entorno.** Codex en la nube, con roles de backend, frontend, integraciones, QA y presentación. Cada rol recibió el alcance y un contrato versionado. La coordinación integró, probó y documentó los resultados.

| Actividad | Rol y solicitud de trabajo | Resultado observable | Decisión |
|---|---|---|---|
| Descubrimiento y planificación | Coordinación. «Lee la guía completa y cruza los entregables con la operación del almacén». | Outcome, reglas, casos de aceptación, arquitectura y backlog WMS-01 a WMS-05. | Mantener una bodega, dos empresas de prueba y un flujo de retiro con cita. Incorporar los módulos pedidos por Julio. |
| Desarrollo de la API | Backend. «Implementa FastAPI, inventario, cortes, citas, retiro, informes, auditoría y cobro, con aislamiento de empresas». | Modelo relacional, transacciones de reserva y retiro, 100 cajas iniciales, comprobante y cargos en centavos. Rama `feat/operacion-almacen`. | Usar un backend modular y una transacción por operación de inventario. Verificar reintentos y concurrencia. |
| Experiencia de uso | Frontend. «Construye la interfaz en español para bodega y cliente, con formularios, gráficos y CSV». | Panel React, navegación por módulos, operaciones guiadas y portal filtrado. Rama `feat/panel-portal`. | Conservar una sola interfaz con vistas por rol y dar prioridad al recorrido de retiro de la sustentación. |
| Automatización | Integraciones. «Configura Compose, tres flujos de n8n, PostgreSQL y correo local, y expón consultas seguras por MCP». | Flujo de pedidos, corte programado, avisos y servidor MCP. Rama `feat/automatizacion-mcp`. | FastAPI valida y escribe. n8n orquesta llamadas y correo. MCP lee por la API con el alcance de la cuenta. |
| Verificación y revisión | QA independiente. «Prueba el caso completo, límites de corte, aislamiento, cupos, reintentos y carreras». | 23 casos aprobados con SQLite y los mismos 23 con PostgreSQL nativo. [Resultados y revisión](../tests/README.md). | Rechazar una cita que se pueda confirmar antes de la hora de corte de una orden reservada. Backend ajustó la validación y QA agregó la regresión. |
| Sustentación | Presentación. «Prepara cinco láminas, arquitectura original y final, cuatro evidencias, bitácora y un recorrido de 3:45». | Diagramas, PPTX editable y guion con tiempos. Rama `docs/sustentacion`. | La factura de la demo se emite con los dos palés-día ya registrados por los datos iniciales. Se corrigió el paso que habría duplicado ese cargo. |

Los hashes de integración y las revisiones equivalentes a PR quedan en [evidencia Git](../docs/evidencias/git.md). El procedimiento reutilizable para revisiones está en [la guía de QA](../skills/qa-almacen/SKILL.md).

# Arquitectura

El sistema es una aplicación web con una API modular. Docker Compose aloja los servicios y su red. Nginx sirve el frontend y enruta las llamadas hacia FastAPI y el webhook de n8n. El operador accede al panel y cada empresa accede a su portal. Los vendedores pueden enviar órdenes a su integración autenticada después de registrar una venta.

| Componente | Responsabilidad y comunicación |
|---|---|
| React y Vite | Interfaz del operador y del cliente, con gráficos, formularios y descargas. Consume rutas `/api` por HTTP a través de Nginx. |
| Nginx | Sirve los archivos compilados y reenvía las rutas de API y recepción de órdenes. |
| FastAPI y SQLAlchemy | Valida sesiones, permisos, transiciones y cargos. Controla cada escritura relacionada dentro de una transacción. Persiste en la base `almacen`. |
| PostgreSQL | Un servidor conserva dos bases y roles separados para la aplicación y n8n. Los volúmenes de Compose preservan datos entre reinicios. |
| n8n | Recibe el webhook, invoca a FastAPI, dispara el corte en horario de Panamá y tramita avisos pendientes. Guarda sus flujos y ejecuciones en `automatizacion`. |
| Mailpit | Recibe por SMTP los correos de la demostración y permite revisarlos en un buzón local. |
| MCP por stdio | Un proceso local ofrece consultas autorizadas de inventario, pedidos e indicadores a un cliente MCP. Usa HTTP contra la API con la sesión configurada. |

```mermaid
flowchart TD
  U[Operador o empresa] --> W[Web React y Nginx]
  S[Sistema del vendedor] --> W
  W -->|API| A[FastAPI]
  W -->|Webhook| N[n8n]
  N -->|HTTP| A
  A -->|SQL| P[(PostgreSQL)]
  N -->|SQL| P
  N -->|SMTP| E[Mailpit]
  M[Cliente MCP] -->|stdio| T[Servidor MCP]
  T -->|HTTP| A
```

## Consistencia de la operación

Una orden conserva la referencia externa del cliente. Se reserva inventario cuando la orden es válida y tiene disponibilidad completa. El empaque conserva el saldo físico y el retiro lo actualiza junto con el comprobante. La facturación consume cargos identificados de servicios prestados y conserva su importe. Los eventos de aviso nacen en la API tras los cambios del negocio y n8n los procesa por separado.

La primera propuesta del proyecto usaba un servidor SMTP genérico. Para la demostración formal se seleccionó Mailpit y se incorporó un MCP local de lectura para verificar la integración de herramientas de IA.

- [Diagrama funcional original](diagramas/Diagrama_Funcional_Original.pdf)
- [Diagrama técnico original](diagramas/Diagrama_Arquitectura_Original.pdf)
- [Redes en Docker Compose](https://docs.docker.com/compose/how-tos/networking/)
- [Servidor MCP](https://modelcontextprotocol.io/docs/develop/build-server)

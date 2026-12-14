# Automatizaciones del almacén

`docker compose up --build` prepara las bases de datos y ejecuta `n8n-init`. El inicializador importa las dos credenciales, importa los flujos y publica cada uno por su identificador. Después arranca el servicio `n8n` con los mismos datos y la misma clave de cifrado. El webhook queda operativo cuando n8n termina de registrar los disparadores de los flujos publicados. Para revisar las ejecuciones en el editor, abre `http://localhost:5678` y crea la cuenta local de n8n cuando aparezca la pantalla inicial.

| Flujo | Inicio | Resultado |
|---|---|---|
| Pedido del vendedor | `POST /webhook/pedidos` con `X-Seller-Key` | Envía el pedido a FastAPI y devuelve el cuerpo y estado HTTP de la API. |
| Corte diario | 15:00 en `America/Panama` | Solicita a FastAPI la ejecución del corte. |
| Avisos de operación | Cada minuto | Lee avisos pendientes, envía correo y confirma los envíos aceptados. |

El webhook de la aplicación lo recibe Nginx en `http://localhost:8080/webhook/pedidos`. El editor de n8n se abre en un puerto de loopback. Las llamadas de los flujos a FastAPI usan la red de Compose. Mailpit recibe SMTP localmente y muestra los mensajes de demostración en `http://localhost:8025`.

Para verificar el pedido del vendedor en PowerShell, ejecuta el siguiente comando desde la raíz. La prueba usa una orden con una unidad y comprueba que el reintento devuelva el mismo identificador.

```powershell
.\scripts\integraciones\Probar-Webhook.ps1
```

La ejecución de pedidos e inventario depende de la clave asignada a la empresa vendedora. La clave de automatización se usa para solicitar cortes y procesar avisos. `n8n-init` crea las credenciales en el arranque a partir de las variables de Compose y las almacena en la base `automatizacion`. El repositorio versiona los flujos y sus referencias a credenciales.

El horario de la regla de negocio es 15:00. Si se acuerda otro horario, se ajustan juntos el corte de FastAPI y el disparador de n8n. Un fallo al enviar un correo conserva el aviso pendiente para el siguiente intento. Un fallo entre la aceptación SMTP y la confirmación a FastAPI permite un reenvío.

Documentación de referencia [CLI de n8n](https://docs.n8n.io/deploy/host-n8n/configure-n8n/use-the-command-line.md), [Schedule Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/), [HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/) y [Mailpit](https://mailpit.axllent.org/docs/).

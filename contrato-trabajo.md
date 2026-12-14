# Contrato de implementación

Proyecto de almacén 3PL de Julio Gudiño. FastAPI conserva las reglas y el estado. React y n8n consumen la API. Cada empresa cliente posee su catálogo, inventario, pedidos, movimientos y facturas. Los compradores designan al transportista. La bodega entrega la carga en Panamá.

## Convenciones

- Todas las rutas usan `/api`. JSON con nombres como se documentan aquí. Identificadores enteros. Instantes ISO 8601 con zona. Fecha de corte en `America/Panama`. Importe en centavos de dólar enteros.
- Credenciales demo `operador@demo.test`, `andina@demo.test`, `istmo@demo.test`, contraseña común `AlmacenDemo2026!`. Son datos de la maqueta local. `POST /api/auth/login` `{email,password}` devuelve `{token,user:{email,name,role,client_id}}`. Roles `OPERATOR` y `CLIENT`. Las rutas de sesión reciben `Authorization: Bearer <token>`. Cliente consulta sus registros. Operador gestiona todas las empresas. Alcance inválido HTTP 403 o 404 según tipo de consulta. Errores incluyen `detail`.
- Sembrar dos clientes. Demo Andina (`id=1`) tiene producto SKU `AND-CAJA`, inventario físico inicial 100 cajas mediante un ingreso `REC-DEMO-100`, y orden `PED-DEMO-020` para comprador costarricense con 20 unidades reservadas y corte de hoy. Cliente Istmo (`id=2`) usa SKU `IST-CAJA`. Los datos definitivos de seed se verifican antes de cerrar el guion.
- La API ofrece OpenAPI y `GET /api/health`. Variables `DATABASE_URL` (PostgreSQL con `postgresql+psycopg://...` o SQLite local), `DEMO_SEED` (1 para demo), `AUTOMATION_KEY` y `SELLER_KEY_ANDINA`, `SELLER_KEY_ISTMO` de configuración. Valores demo de integración `demo-automatizacion-local`, `demo-venta-andina-local`, `demo-venta-istmo-local`. Configuración de Compose mantiene exposiciones en loopback. Consultas de clientes y MCP siempre pasan por la API.

## Lectura para la interfaz

`GET /api/workspace?client_id=1` con sesión. El filtro es opcional y el cliente autenticado queda restringido a su empresa. Devuelve estas listas. Campos adicionales son compatibles.

| Clave | Campos |
|---|---|
| `clients` | `id`, `name`, `code`, `email` |
| `products` | `id`, `client_id`, `sku`, `name`, `physical`, `reserved`, `available` |
| `receipts` | `id`, `client_id`, `product_id`, `reference`, `expected`, `accepted`, `damaged`, `occurred_at` |
| `orders` | `id`, `client_id`, `external_id`, `buyer`, `country`, `status`, `created_at`, `cut_date`, `items` (`product_id`, `quantity`), `packages`, `packed_at`, `picked_up_at` |
| `appointments` | `id`, `order_id`, `carrier`, `starts_at`, `status` |
| `pickups` | `id`, `order_id`, `carrier`, `packages`, `occurred_at`, `proof` |
| `incidents` | `id`, `client_id`, `order_id`, `kind`, `detail`, `status`, `created_at` |
| `events` | `client_id`, `order_id`, `event`, `detail`, `occurred_at` |
| `invoices` | `id`, `client_id`, `period`, `total_cents`, `lines` (`code`, `description`, `quantity`, `unit_cents`, `total_cents`), `number`, `issued_at` |

`GET /api/reports/movements.csv?client_id=1&from_date=AAAA-MM-DD&to_date=AAAA-MM-DD` exporta movimientos filtrados. Filtros opcionales.

## Acciones con sesión de operador

| Método y ruta | Entrada y efecto |
|---|---|
| `POST /api/clients` | `{name,code,email}`. Alta de cliente. Las cuentas de acceso de demo se aprovisionan en el seed. |
| `POST /api/products` | `{client_id,sku,name}`. Crea producto con inventario en cero. SKU único dentro del cliente. |
| `POST /api/receipts` | `{client_id,product_id,reference,expected,accepted,damaged}`. Recepción de una referencia de producto, acepta solo unidades conformes para stock y abre incidencia por diferencia o daño. |
| `POST /api/orders` | `{client_id,external_id,buyer,country,items:[{product_id,quantity}]}`. Valida propiedad, registra orden y reserva todo o marca `PENDING_STOCK`. |
| `POST /api/orders/{id}/reserve` | `{}`. Reintenta reserva de orden con faltante. |
| `POST /api/cuts/run` | `{}`. Procesa órdenes reservadas con corte aplicable al día de Panamá. Respuesta con cantidad de órdenes procesadas. |
| `POST /api/orders/{id}/pack` | `{packages}`. Registra empaque de una orden en preparación y la deja `READY`. |
| `POST /api/orders/{id}/appointment` | `{carrier,starts_at}`. Registra o reprograma la cita. Ventanas de una hora con cupo de una orden en la maqueta, sin sobrepasar el cupo. Se admite la ventana en curso. |
| `POST /api/orders/{id}/pickup` | `{carrier}`. Orden lista y cita confirmada en curso; valida transportista, genera `proof` y registra salida física en una transacción. |
| `POST /api/incidents` | `{client_id,order_id,kind,detail}`. `order_id` opcional. |
| `POST /api/incidents/{id}/resolve` | `{}`. Cierra incidencia. |
| `POST /api/billing/storage` | `{client_id,reference,pallet_days}`. Registra el almacenaje medido en palés-día. |
| `POST /api/invoices` | `{client_id,period}` (`AAAA-MM`). Agrupa cargos sin facturar del cliente y período en comprobante de demostración. |

Estados de orden: `PENDING_STOCK`, `RESERVED`, `IN_PREPARATION`, `READY`, `PICKED_UP`. Las citas son independientes del estado de la orden. Antes de 15:00 entra al corte del día, desde 15:00 pasa al siguiente día calendario. Un corte repetido conserva el estado de las órdenes ya procesadas. Inventario disponible = físico − reservado. Recepción aumenta físico, reserva aumenta reservado, retiro resta ambos. Ninguna operación de otro cliente toca esos saldos. Cargo demo recepción $5, almacenaje $3 por palé-día, empaque $4 por orden y salida $3 por orden. Confirmar tarifas y resultado según seed antes de grabar cifras.

## Integraciones

| Método y ruta | Autorización y contrato |
|---|---|
| `POST /api/integrations/orders` | `X-Seller-Key` asociado al cliente. `{external_id,buyer,country,items:[{sku,quantity}]}`. Devuelve la orden, conserva una sola orden para el mismo cliente y referencia, y devuelve 409 si un reintento con la misma referencia cambia los datos. |
| `POST /api/integrations/cuts/run` | `X-Automation-Key`. `{}`. Misma regla del corte de operación. |
| `GET /api/integrations/notifications` | `X-Automation-Key`. Lista JSON `[{id,to,subject,body}]` de avisos pendientes. |
| `POST /api/integrations/notifications/{id}/sent` | `X-Automation-Key`. `{}`. Confirma envío. |

Nginx publica `/` y `/api/`. Reenvía `POST /webhook/pedidos` a `n8n:5678`. n8n llama a `http://api:8000`. Zona de n8n `America/Panama`. `db:5432` contiene bases y usuarios separados para aplicación y automatización. Usar Mailpit como SMTP local de demo si se verifica. MCP por stdio con sesión o credenciales autorizadas para leer inventario, pedidos e indicadores. El contrato documenta la aplicación propuesta y se reconcilia con la implementación comprobada.

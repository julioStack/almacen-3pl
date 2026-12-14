# Modelo de datos

| Entidad | Relación y uso |
|---|---|
| `clients`, `users` | Una empresa tiene varias cuentas de cliente. Un operador actúa sobre la bodega. La sesión determina el alcance de lectura. |
| `products` | Cada producto pertenece a una empresa. El SKU es único dentro de su empresa. Los saldos físico y reservado determinan la disponibilidad. |
| `receipts`, `stock_movements` | La recepción relaciona empresa, producto, referencia y cantidades. Los movimientos enlazan el producto y el origen de la entrada o salida. |
| `orders`, `order_lines` | Una orden pertenece a un cliente y contiene una o varias líneas de producto. La referencia externa es única para ese cliente. Guarda estado, fecha del corte y bultos. |
| `appointments`, `pickups` | La cita incluye franja y transportista. El retiro registra el transportista efectivo, fecha, bultos y comprobante. Cada orden tiene hasta un retiro confirmado. |
| `incidents`, `audit_events` | Conservan diferencias y eventos, asociados al cliente y a la orden cuando aplica. |
| `tariffs`, `service_charges`, `invoices` | Las tarifas se configuran por empresa y servicio. Cada cargo conserva el precio aplicado y el evento de origen. La factura agrupa cargos por cliente y período. |
| `notifications` | Guarda avisos de eventos del negocio y su estado de tramitación para n8n. |

```mermaid
erDiagram
    CLIENTS ||--o{ PRODUCTS : posee
    CLIENTS ||--o{ ORDERS : solicita
    PRODUCTS ||--o{ RECEIPTS : ingresa
    PRODUCTS ||--o{ STOCK_MOVEMENTS : registra
    ORDERS ||--|{ ORDER_LINES : contiene
    PRODUCTS ||--o{ ORDER_LINES : detalla
    ORDERS ||--o| APPOINTMENTS : agenda
    ORDERS ||--o| PICKUPS : concluye
    CLIENTS ||--o{ SERVICE_CHARGES : genera
    CLIENTS ||--o{ INVOICES : recibe
    INVOICES o|--|{ SERVICE_CHARGES : liquida
```

La operación usa centavos enteros para evitar errores de redondeo binario. El corte se calcula en la zona `America/Panama`. Los instantes del historial conservan una zona o se serializan en UTC con desplazamiento explícito.

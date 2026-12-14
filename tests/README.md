# Plan de pruebas Python

## Alcance y supuestos

Las pruebas cubren las reglas de corte y dinero en `backend/app/domain.py` y las operaciones de `backend/app/main.py`. Cada prueba de API carga un catálogo de demostración sin movimientos previos y usa una hora UTC fija. Las decisiones de corte, consulta y retiro se evalúan en la zona `America/Panama`.

## Casos propuestos

| ID | Tipo | Archivo o función | Entrada | Resultado esperado | Justificación |
|---|---|---|---|---|---|
| U01 | Normal | `cut_date_for` | 14:59:59 de Panamá | Corte del mismo día | Una orden dentro del plazo se prepara en la jornada asignada. |
| U02 | Límite | `cut_date_for` | 15:00 de Panamá | Corte del siguiente día calendario | Define el instante exacto del cambio. |
| U03 | Límite | `cut_date_for` | 01:00 UTC del 15 de diciembre | Corte del 15 de diciembre en Panamá | Comprueba que el día local precede al cambio de fecha UTC. |
| U04 | Límite | `cut_date_for` | Corte configurado a las 11:30 y orden a esa hora | Corte del siguiente día | Comprueba la frontera con una configuración distinta. |
| U05 | Normal | `amount_cents` | Tres unidades a 107 centavos | 321 centavos enteros | Los cargos conservan centavos exactos. |
| A01 | Normal | Recepción, orden, corte, cita, retiro y factura | 100 cajas ingresadas, 20 retiradas, dos palés-día | 80 cajas, comprobante e importe de 1.800 centavos | Comprueba el flujo completo y los cuatro servicios facturados. |
| A02 | Error esperado | Sesión, portal e informes | Una cuenta cliente consulta o modifica datos fuera de su alcance | Acceso denegado y datos del portal acotados a su empresa | Comprueba el aislamiento de clientes desde la API. |
| A03 | Error esperado | Órdenes | El operador relaciona un pedido de Andina con un producto de Istmo | Solicitud rechazada e inventario intacto | Evita una reserva sobre existencias ajenas al pedido. |
| A04 | Límite | Ingresos e incidencias | 10 esperadas, 7 aceptadas, 2 dañadas | 7 disponibles, incidencia y resolución registrables | Solo las unidades aceptadas ingresan al inventario. |
| A05 | Error esperado | Ingresos | Cantidad aceptada negativa | HTTP 422 y cero movimientos | Comprueba la validación antes de modificar existencias. |
| A06 | Límite | Reserva | Una de dos líneas carece de stock | Reserva pendiente sin efecto parcial. Tras reponer, se reservan ambas líneas. | Comprueba la atomicidad de la reserva completa. |
| A07 | Límite | Corte diario | Una orden antes de las 15:00, otra justo al corte y ejecución repetida | La primera se procesa y la segunda sigue reservada para el día siguiente | Evita adelantar órdenes y procesarlas dos veces. |
| A08 | Límite | Integración de ventas | Misma referencia y datos, luego datos distintos | Mismo pedido en el reenvío idéntico y HTTP 409 si cambian los datos | Evita reservar dos veces ante un reintento. |
| A09 | Límite | Reserva concurrente | Dos pedidos simultáneos para las últimas 20 cajas | Una reserva y un pedido pendiente, con disponible igual a cero | Comprueba la contención cuando dos pedidos compiten por el mismo stock. |
| A10 | Límite | Citas | Dos órdenes para la misma hora, seguidas de una reprogramación | HTTP 409 con cupo ocupado. Tras mover la primera cita, la segunda entra. | Comprueba el cupo aun si se expresa la misma hora con distinta zona. |
| A11 | Error esperado | Retiro | Se presenta otro transportista o se registra dos veces un retiro | Se libera el pedido una sola vez y se emite un solo comprobante | Protege existencias y trazabilidad de salida. |
| A12 | Error esperado | Retiro | Solicitud antes del turno confirmado | Pedido listo, cita vigente e inventario intacto | Verifica la franja autorizada de entrega. |
| A13 | Límite | Facturación | Período sin cargos seguido de emisión y reintento del período correcto | Una sola factura y ningún cargo duplicado | Los cargos se asignan a su período y se facturan una vez. |
| A14 | Normal | Exportación CSV | Fechas que incluyen o excluyen un ingreso | Una fila para la fecha del movimiento y CSV vacío para la fecha posterior | Comprueba el filtro por fecha local. |
| A15 | Límite | Avisos | Credencial equivocada, consulta válida y confirmación repetida | Acceso inválido denegado y aviso confirmado ausente de pendientes | Comprueba la autorización entre servicios y el cierre del aviso. |
| A16 | Normal | Clientes y productos | Se agrega un tercer cliente después del catálogo de muestra | Identificador nuevo y recepción ligada a la nueva cuenta | Comprueba que el catálogo inicial conserve la numeración de altas. |
| A17 | Límite | Facturación concurrente | Dos solicitudes simultáneas para los mismos palés-día | Una factura por 600 centavos | Evita que el mismo servicio se facture dos veces. |
| A18 | Límite | Citas y corte | Pedido reservado para las 15:00 con solicitud de la ventana de 14:00 | HTTP 409. Una cita a partir de las 15:00 puede confirmarse. | Protege la promesa de retiro mientras la orden espera preparación. |

## Cobertura

La suite combina pruebas unitarias, pruebas HTTP y concurrencia de reservas y facturas. Las pruebas HTTP usan SQLite temporal por defecto. Si se define `ALMACEN_TEST_POSTGRES_URL` con una base de pruebas PostgreSQL, la misma suite ejecuta cada caso en un esquema nuevo y lo elimina al terminar. Esa cuenta requiere permiso de creación de esquemas en la base elegida.

## Estado

Ejecución desde el directorio raíz con las dependencias del backend instaladas.

```powershell
$env:PYTHONPATH = 'backend'
python -m unittest discover -s tests -v
```

```bash
PYTHONPATH=backend python -m unittest discover -s tests -v
```

La misma suite aprobó 23 casos en SQLite 3.53.1 y PostgreSQL nativo 18.7. Consulta `resultados-sqlite.txt`, `resultados-postgresql.txt` y `revision-qa.md` para ver el resultado y los hallazgos.

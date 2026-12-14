# Outcome

**Proyecto.** Sistema de gestión de almacén, retiros programados y facturación para un operador logístico en Panamá.

**Necesidad.** Una bodega de logística para terceros recibe mercancía de varias empresas y prepara pedidos para compradores de diferentes países. El comprador designa al transportista que recoge en Panamá. La bodega necesita conciliar cantidades, preparar por corte, asignar una cita, registrar el retiro y respaldar los cargos de servicio. Cada empresa necesita consultar sus movimientos y facturas.

**Resultado esperado.** El operador puede completar el flujo desde el ingreso hasta el comprobante de retiro y la facturación. El portal permite a cada empresa verificar sus existencias, el estado de sus órdenes y sus registros. La bodega puede reconstruir el movimiento desde su origen hasta su comprobante.

| Evidencia de éxito en la demo | Resultado esperado |
|---|---|
| Recibir 100 cajas, reservar 20 y confirmar la salida | 80 cajas físicas y saldo reservado en cero tras el retiro. |
| Reintentar una orden y ejecutar el corte dos veces | Una sola orden y una sola inclusión en preparación. |
| Abrir el portal con otra empresa | Se observan los registros de esa empresa y se rechazan consultas de la primera. |
| Emitir cargos de recepción, almacenaje, empaque y salida | La factura muestra conceptos trazables, unidades, tarifas y total aritmético. |
| Probar un transportista distinto al designado | Se rechaza el retiro y el saldo permanece intacto. |

La propuesta toma como referencia los servicios publicados por J. Cain y Maersk. Las tarifas, nombres de empresas y datos de la demo son ficticios.

- [J. Cain, operación logística farmacéutica](https://www.jcain.com/como-funciona-el-hub-regional-de-logistica-farmaceutica/)
- [Maersk, almacenes en Latinoamérica](https://www.maersk.com/local-information/latin-america/warehousing-and-distribution/local-warehouses)

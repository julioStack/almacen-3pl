# Criterios de aceptación

| ID | Dado | Cuando | Entonces | Regla |
|---|---|---|---|---|
| CA-01 | Dos empresas con catálogo y datos | Una cuenta cliente abre el portal o exporta movimientos | Se incluyen exclusivamente los registros de su empresa. | BR-01 |
| CA-02 | Una recepción para 100 cajas | Se aceptan 100 cajas | El movimiento tiene referencia y el físico aumenta en 100. | BR-02 |
| CA-03 | Disponibilidad inferior a la cantidad pedida | Llega la orden | Queda pendiente y las existencias se conservan. Si se repone el stock, se reintenta la reserva. | BR-03 |
| CA-04 | 100 cajas físicas, 20 reservadas y una orden elegible | Se ejecuta el corte y se empaca | La orden queda lista, con 100 físicas y 80 disponibles mientras espera retiro. | BR-03–05 |
| CA-05 | Una orden llega a las 14:59 y otra a las 15:00 hora de Panamá | Se calcula el corte | La primera entra en el día y la segunda al día siguiente. | BR-04 |
| CA-06 | El cupo de una franja está ocupado | Otra orden solicita ese mismo horario | Se devuelve conflicto y se conserva la cita anterior. | BR-05 |
| CA-07 | Pedido listo, 20 reservadas y cita vigente | Retira el transportista designado | Se emite un comprobante, el físico queda en 80 y la reserva en cero. | BR-06 |
| CA-08 | Una cita vigente | Se intenta retirar con otro transportista | Se rechaza la salida y se conservan inventario y pedido. | BR-06 |
| CA-09 | Una orden con referencia externa registrada | El vendedor repite el mismo mensaje o cambia su contenido | El primer caso recupera la orden y el segundo genera conflicto. | BR-07 |
| CA-10 | Una recepción, dos palés-día, un empaque y una salida | Se factura el período | El documento detalla USD 5 + USD 6 + USD 4 + USD 3, total USD 18. Una segunda emisión excluye cargos ya facturados. | BR-08 |
| CA-11 | Hay ingresos, salidas e incidencias | El operador consulta el panel e informes | Ve estados, movimientos filtrados e historial. | BR-09 |
| CA-12 | Están disponibles API y n8n | El vendedor envía la orden, corre el corte y se procesan avisos | La API registra los cambios y el aviso llega al buzón local de demostración. | BR-10 |
| CA-13 | Un agente usa MCP con una sesión de cliente | Consulta un pedido ajeno | La API impide acceder a ese registro. | BR-01, BR-10 |

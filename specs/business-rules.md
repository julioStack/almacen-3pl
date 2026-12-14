# Reglas de negocio

| ID | Regla verificable |
|---|---|
| BR-01 | El cliente autenticado consulta los registros y documentos de su propia empresa. El operador registra operaciones para la empresa seleccionada y la API valida que los recursos relacionados pertenezcan a esa empresa. |
| BR-02 | Una recepción documenta unidades esperadas, aceptadas y dañadas. Las unidades aceptadas aumentan el saldo físico. Las diferencias y daños quedan registrados como incidencias. |
| BR-03 | La reserva se completa para todas las líneas de la orden cuando hay disponibilidad. Si falta producto, la orden queda pendiente de inventario y se puede volver a evaluar. El disponible equivale al físico menos lo reservado. |
| BR-04 | Las órdenes se procesan según la hora de Panamá. Una orden recibida antes de las 15:00 entra al corte del día. Una recibida a las 15:00 o después entra al siguiente día calendario. El corte mueve a preparación las órdenes reservadas que ya son elegibles. |
| BR-05 | El operador registra una cantidad positiva de bultos al empacar una orden en preparación. Se confirma una franja horaria dentro del cupo y se asocia el transportista designado. |
| BR-06 | El retiro requiere pedido listo, cita confirmada en curso y transportista autorizado. La confirmación registra hora, bultos, comprobante y salida, y resta las unidades físicas y reservadas en una sola transacción. |
| BR-07 | La misma referencia externa por cliente y los mismos datos devuelven la orden existente. Si la referencia se reusa con datos distintos, la API devuelve conflicto. Las transiciones de negocio protegen el stock contra reintentos y operaciones concurrentes. |
| BR-08 | Facturación cobra el servicio de bodega a la empresa contratante. El prototipo registra recepción, palés-día, empaque y manejo de salida. Las tarifas de demostración son USD 5, 3, 4 y 3, respectivamente. La factura de demostración agrupa cargos pendientes del cliente y período y conserva las tarifas aplicadas. |
| BR-09 | Las incidencias enlazan empresa y, cuando corresponde, pedido. El historial conserva las operaciones y sus marcas de tiempo. Los informes pueden consultarse por empresa y fechas. |
| BR-10 | n8n recibe órdenes, solicita el corte a la API y procesa avisos por correo. FastAPI valida los cambios. El servidor MCP consulta la API con permisos de lectura de la sesión usada. |

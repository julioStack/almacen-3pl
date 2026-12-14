# Guion de sustentación

Proyecto final de Tópicos Especiales II. Julio Gudiño, 1GS-242. Prof. Regis Rivera.

## Antes de presentar

1. Inicia el proyecto según el `README.md`. En Docker, abre [la aplicación](http://localhost:8080) y deja lista la sesión de operador con `operador@demo.test`. La contraseña de demostración es `AlmacenDemo2026!`.
2. Filtra la empresa **Andina**. Comprueba que el ingreso `REC-DEMO-100` muestre 100 cajas aceptadas y que el pedido `PED-DEMO-020` tenga 20 unidades. Para este recorrido, parte del estado de demostración inicial, con ese pedido pendiente de empaque o retiro.
3. Deja abierta una ventana privada con la sesión de `andina@demo.test` y la misma contraseña de demostración. Así puedes alternar entre el trabajo del operador y la consulta del cliente.

## Cinco láminas y demo en 3 min 45 s

| Tiempo | Qué presentar |
|---|---|
| 0:00–0:25 | **Problema.** «Una bodega en Panamá administra existencias de varias empresas. Cuando uno de sus clientes vende, la bodega prepara la orden y la entrega al transportista que designa el comprador. El sistema reúne la operación, la consulta del cliente y los cargos de la bodega». |
| 0:25–0:50 | **Arquitectura original.** «El diseño propuso dos entradas por Nginx. El navegador abre el portal y el sistema de ventas envía las órdenes a un webhook. FastAPI gestiona los datos del almacén y n8n coordina la operación automatizada». |
| 0:50–1:20 | **Arquitectura final.** «La API decide qué puede cambiar y qué información puede ver cada empresa. n8n llama a la API para recibir órdenes, ejecutar el corte de Panamá y procesar avisos. En la demo, Mailpit captura los correos y el servidor MCP consulta el estado con permisos de lectura». |
| 1:20–1:55 | **Evidencias y AI Development Log.** «Definí el problema comercial y el alcance. Los agentes trabajaron sobre un contrato común en backend, interfaz, automatización, QA y documentación. Quedaron versiones en Git, reglas y criterios escritos, el modelo de datos y pruebas de los flujos críticos». Muestra la bitácora en la lámina y conserva el repositorio abierto para las preguntas. |
| 1:55–3:45 | **Demo.** Presenta las 100 cajas de Andina, el retiro de las 20 reservadas y el saldo de 80. Termina mostrando la factura en el portal de Andina. |

## Recorrido de la demo

| Tiempo de exposición | Acción en la aplicación | Qué debe quedar visible |
|---|---|---|
| 1:55–2:13 | Abre **Ingresos** con el filtro Andina y ubica `REC-DEMO-100`. Pasa a **Pedidos** y selecciona `PED-DEMO-020`. | El ingreso de 100 cajas y la orden de salida de 20. |
| 2:13–2:36 | Pulsa **Ejecutar corte** si el pedido sigue reservado. Registra **2 bultos** con **Registrar empaque**. | El pedido cambia a **Listo para retiro**. |
| 2:36–3:03 | Escribe `Transporte Pacífico`, pulsa **Usar franja en curso** y **Confirmar cita**. Pulsa **Confirmar retiro** con el mismo transportista. | Estado **Retirado** y comprobante de salida. |
| 3:03–3:28 | En **Facturación** selecciona Andina y el período del movimiento. Pulsa **Generar factura**. La muestra inicial ya incluye los dos palés-día con referencia `ALM-DEMO-002`. | Recepción $5, almacenaje $6, empaque $4 y manejo de salida $3. Total $18. |
| 3:28–3:45 | Abre el portal de Andina en la ventana privada y actualiza. | El saldo físico queda en **80**. El cliente consulta su retiro, comprobante y factura. |

## Preguntas de sustentación

- **¿Qué cambia al reservar?** El inventario físico sigue en 100, el reservado aumenta a 20 y el disponible queda en 80. El retiro confirmado baja el físico a 80 y libera esa reserva.
- **¿Cómo se decide el corte?** Una orden antes de las 15:00 de Panamá entra al corte de ese día. Desde esa hora se asigna al siguiente día calendario. n8n solicita la ejecución programada y FastAPI aplica las reglas.
- **¿Qué hace segura una salida?** FastAPI exige que el pedido esté listo, que la cita esté confirmada y dentro de su franja, y que el transportista coincida con el designado. La salida y el ajuste de inventario se registran en una transacción.
- **¿Quién paga la factura?** La empresa contratante del almacén paga los servicios. El comprobante de la demo detalla recepción, almacenaje, empaque y manejo de salida.
- **¿Qué acceso tiene MCP?** El servidor MCP lee datos a través de FastAPI con una sesión autorizada. La API aplica el alcance de esa cuenta cuando devuelve inventario, pedidos e indicadores.

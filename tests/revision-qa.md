# Revisión técnica independiente

## Resumen

El agente de QA revisó los módulos Python de `backend/app/`, las consultas MCP y la suite automatizada. La comprobación de sintaxis de los 14 archivos figura en `resultados-sintaxis.txt`. Se inspeccionaron las transacciones, el aislamiento por empresa, la validación de entradas, el manejo de credenciales, los estados, la trazabilidad y los cálculos de facturación.

## Hallazgos

| Archivo y línea | Severidad | Evidencia | Problema | Corrección |
|---|---|---|---|---|
| `backend/app/domain.py:231` y `:244–248` | Medio | La revisión inicial mostró que la cita de una orden reservada se comparaba con la fecha de corte. Una cita a las 14:00 del mismo día podía confirmarse para una orden que entraba a preparación en el corte de las 15:00. | Se podía prometer una franja anterior a la liberación de la orden. | El agente de backend añadió la comparación con la fecha y la hora de corte. La regresión `test_reserved_order_cannot_book_a_window_before_its_cut` pasó en SQLite y PostgreSQL. |
| `backend/app/security.py:46–52` | Medio | La comparación de firma emplea `compare_digest` con cadenas, que requiere caracteres ASCII. El control del formato se incorporó antes de comparar. | Una credencial con firma fuera del formato esperado podía generar un error interno durante la validación. | La función comprueba la firma con `isascii()` y devuelve una sesión inválida si el formato falla. El control de automatización compara resúmenes SHA-256 en `backend/app/main.py:92–94`. La comprobación fue por revisión de código. |

El bloqueo transaccional de `backend/app/database.py:49–57` protegió el saldo y los cargos en las carreras reproducidas. En ambos motores, dos pedidos por las últimas 20 cajas dejaron una reserva válida y un pedido pendiente, y dos emisiones concurrentes produjeron una sola factura por el almacenaje.

## Pruebas recomendadas

| Tipo | Caso | Evidencia de la ejecución |
|---|---|---|
| Normal | Ingresar 100 cajas, reservar 20, empacar, dar cita, registrar el retiro y facturar cuatro servicios. | 80 cajas físicas, reserva cero, comprobante y factura de USD 18. |
| Límite | Ejecutar el corte repetidamente, pedir una cita en una franja ocupada y reservar o facturar con dos solicitudes simultáneas. | Estados, saldo y cargos consistentes en los dos motores. |
| Error esperado | Consultar otra empresa, enviar ingreso inválido o solicitar retiro con un transportista distinto. | Las solicitudes se rechazan y el estado operativo queda consistente. |

## Resultado final

| Motor | Configuración probada | Resultado |
|---|---|---|
| SQLite 3.53.1 | Archivo temporal por prueba HTTP | 23 de 23 aprobadas. |
| PostgreSQL 18.7 | Proceso nativo con esquema desechable por prueba HTTP y psycopg 3.3.10 | 23 de 23 aprobadas. |

La misma suite ejecutó cinco pruebas unitarias y dieciocho HTTP en cada pasada, incluidas las dos de concurrencia. Los registros `resultados-sqlite.txt` y `resultados-postgresql.txt` conservan los nombres de las pruebas y el resultado de `unittest`. El entorno compartido mostró un aviso de deprecación de Starlette TestClient con httpx mientras ejecutaba la suite.

---
name: qa-almacen
description: Revisa un cambio que afecta inventario, citas, retiros, facturación o acceso de clientes al almacén.
---

# Comprobar reglas del almacén

1. Lee las reglas y criterios especificados en `specs/business-rules.md` y `specs/acceptance-criteria.md` para el cambio.
2. Identifica qué clientes, estados y saldos intervienen. Observa los saldos antes y después de la operación.
3. Ejecuta `python -m unittest discover -s tests -v` con las dependencias del proyecto y `PYTHONPATH=backend`. Registra el motor y el resultado.
4. Para cambios con transacciones, ejecuta también la suite con `ALMACEN_TEST_POSTGRES_URL` apuntando a una base de verificación. La suite de QA crea esquemas aislados.
5. Revisa una transición exitosa, un límite y un rechazo. Comprueba que el rechazo conserve el saldo, el estado y los cargos.
6. Registra el hallazgo con el archivo, la evidencia, el ajuste y la prueba que lo comprueba. Vincúlalo al issue de la rama.

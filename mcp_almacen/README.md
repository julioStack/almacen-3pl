# Consultas del almacén mediante MCP

El servidor se inicia por `stdio`. Usa la sesión de la API para consultar los registros autorizados y ofrece un recurso con las reglas escritas y un prompt para revisar un retiro.

| Elemento | Uso |
|---|---|
| `consultar_inventario` | Obtiene stock físico, reservado y disponible, con filtro de cliente o SKU. |
| `consultar_pedido` | Busca por referencia y trae estado, cita y comprobante. |
| `resumen_operativo` | Cuenta pedidos por estado, ingresos, retiros e incidencias. |
| `almacen://specs/reglas` | Lee las reglas de negocio versionadas. |
| `revisar_retiro` | Prepara una revisión del estado y la evidencia para una orden concreta. |

Con la aplicación iniciada y los datos de demo, la comprobación por MCP se ejecuta desde PowerShell en la raíz del proyecto.

```powershell
python -m pip install -r .\mcp_almacen\requirements.txt
python .\scripts\integraciones\validar_mcp.py
```

El cliente MCP abre una sesión, invoca las tres herramientas, lee las reglas, obtiene el prompt y comprueba que Andina solo consulte sus registros.

Para un cliente MCP compatible, configura `python .\mcp_almacen\server.py` como comando con el mismo entorno de Python. Pasa `ALMACEN_API_BASE` y `ALMACEN_TOKEN` como variables del proceso. El token se obtiene de `POST /api/auth/login`. Para una demo local, se pueden pasar `ALMACEN_MCP_EMAIL` y `ALMACEN_MCP_PASSWORD` para que el servidor solicite su sesión. La API aplica el alcance de la cuenta en cada consulta.

Referencia [SDK de Python para MCP](https://github.com/modelcontextprotocol/python-sdk).

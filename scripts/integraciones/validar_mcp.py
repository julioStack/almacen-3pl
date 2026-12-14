"""Negocia MCP por stdio y verifica la consulta de la cuenta demo de Andina."""

import argparse
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def verificar(base_url: str) -> None:
    servidor = Path(__file__).resolve().parents[2] / "mcp_almacen" / "server.py"
    parametros = StdioServerParameters(
        command=sys.executable,
        args=[str(servidor)],
        env={
            "ALMACEN_API_BASE": base_url,
            "ALMACEN_MCP_EMAIL": "andina@demo.test",
            "ALMACEN_MCP_PASSWORD": "AlmacenDemo2026!",
        },
    )
    async with stdio_client(parametros) as (recibe, envia):
        async with ClientSession(recibe, envia) as sesion:
            await sesion.initialize()
            listado = await sesion.list_tools()
            assert {tool.name for tool in listado.tools} == {
                "consultar_inventario", "consultar_pedido", "resumen_operativo",
            }
            assert all(tool.annotations and tool.annotations.readOnlyHint for tool in listado.tools)

            inventario = await sesion.call_tool("consultar_inventario", {"sku": "AND-CAJA"})
            assert not inventario.isError, inventario.content
            productos = inventario.structuredContent["result"]
            assert len(productos) == 1 and productos[0]["cliente_id"] == 1
            saldos = productos[0]
            assert saldos["fisico"] - saldos["reservado"] == saldos["disponible"]

            pedido = await sesion.call_tool("consultar_pedido", {"referencia": "PED-DEMO-020"})
            assert not pedido.isError, pedido.content
            assert pedido.structuredContent["result"][0]["cliente_id"] == 1

            resumen = await sesion.call_tool("resumen_operativo", {})
            assert not resumen.isError and resumen.structuredContent["clientes"] == 1

            recursos = await sesion.list_resources()
            assert "almacen://specs/reglas" in {str(recurso.uri) for recurso in recursos.resources}
            reglas = await sesion.read_resource("almacen://specs/reglas")
            assert "BR-06" in reglas.contents[0].text and "15:00" in reglas.contents[0].text

            prompts = await sesion.list_prompts()
            assert "revisar_retiro" in {prompt.name for prompt in prompts.prompts}
            revision = await sesion.get_prompt("revisar_retiro", {"referencia": "PED-DEMO-020"})
            assert "PED-DEMO-020" in revision.messages[0].content.text

            denegado = await sesion.call_tool("consultar_inventario", {"cliente_id": 2})
            assert denegado.isError, "La cuenta Andina consiguió consultar al cliente Istmo"

            print("MCP stdio OK · tres herramientas, lectura de reglas, prompt y aislamiento por cliente")
            print(f"AND-CAJA · físico {saldos['fisico']} · reservado {saldos['reservado']} · disponible {saldos['disponible']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8080/api")
    asyncio.run(verificar(parser.parse_args().api))

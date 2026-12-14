"""Herramientas MCP de lectura para una cuenta del almacén."""

import os
from collections import Counter
from pathlib import Path
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations


mcp = FastMCP("Almacén 3PL")
REGLAS = Path(__file__).resolve().parents[1] / "specs" / "business-rules.md"
LECTURA = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)
ESTADOS = {
    "PENDING_STOCK": "Pendiente de inventario",
    "RESERVED": "Reservado",
    "IN_PREPARATION": "En preparación",
    "READY": "Listo para retiro",
    "PICKED_UP": "Retirado",
}


def _espacio(cliente_id: int | None) -> dict[str, Any]:
    origen = os.environ.get("ALMACEN_API_BASE", "http://127.0.0.1:8080/api")
    token = os.environ.get("ALMACEN_TOKEN", "").strip()
    filtros = {"client_id": cliente_id} if cliente_id is not None else {}

    try:
        with httpx.Client(base_url=origen.rstrip("/") + "/", timeout=8, trust_env=False) as http:
            if not token:
                correo = os.environ.get("ALMACEN_MCP_EMAIL")
                contrasena = os.environ.get("ALMACEN_MCP_PASSWORD")
                if not correo or not contrasena:
                    raise RuntimeError("Configura una sesión del almacén para realizar la consulta MCP.")
                sesion = http.post("auth/login", json={"email": correo, "password": contrasena})
                sesion.raise_for_status()
                token = sesion.json()["token"]

            consulta = http.get("workspace", params=filtros, headers={"Authorization": f"Bearer {token}"})
            consulta.raise_for_status()
            return consulta.json()
    except httpx.HTTPStatusError as error:
        estado = error.response.status_code
        if estado in {401, 403, 404}:
            raise RuntimeError(f"La API rechazó el acceso solicitado (HTTP {estado}).") from None
        raise RuntimeError(f"La API de almacén no pudo completar la consulta (HTTP {estado}).") from None
    except httpx.RequestError:
        raise RuntimeError("No se pudo establecer conexión con la API del almacén.") from None


@mcp.tool(annotations=LECTURA)
def consultar_inventario(sku: str | None = None, cliente_id: int | None = None) -> list[dict[str, Any]]:
    """Consulta saldos físicos, reservados y disponibles por producto del cliente autorizado."""
    productos = _espacio(cliente_id)["products"]
    codigo = sku.strip().casefold() if sku is not None else None
    return [
        {
            "cliente_id": producto["client_id"],
            "sku": producto["sku"],
            "producto": producto["name"],
            "fisico": producto["physical"],
            "reservado": producto["reserved"],
            "disponible": producto["available"],
        }
        for producto in productos
        if codigo is None or producto["sku"].casefold() == codigo
    ]


@mcp.tool(annotations=LECTURA)
def consultar_pedido(referencia: str, cliente_id: int | None = None) -> list[dict[str, Any]]:
    """Busca una orden autorizada por referencia y consulta su estado, cita y comprobante."""
    espacio = _espacio(cliente_id)
    citas = {cita["order_id"]: cita for cita in espacio["appointments"]}
    retiros = {retiro["order_id"]: retiro for retiro in espacio["pickups"]}
    resultados = []

    for orden in espacio["orders"]:
        if orden["external_id"].casefold() != referencia.strip().casefold():
            continue
        cita = citas.get(orden["id"], {})
        retiro = retiros.get(orden["id"], {})
        resultados.append({
            "cliente_id": orden["client_id"],
            "referencia": orden["external_id"],
            "estado": ESTADOS.get(orden["status"], orden["status"]),
            "fecha_corte": orden["cut_date"],
            "cita": cita.get("starts_at"),
            "estado_cita": cita.get("status"),
            "bultos": orden["packages"],
            "comprobante": retiro.get("proof"),
        })
    return resultados


@mcp.tool(annotations=LECTURA)
def resumen_operativo(cliente_id: int | None = None) -> dict[str, Any]:
    """Cuenta ingresos, órdenes por estado, retiros e incidencias de las empresas autorizadas."""
    espacio = _espacio(cliente_id)
    conteo = Counter(orden["status"] for orden in espacio["orders"])
    return {
        "clientes": len(espacio["clients"]),
        "ingresos": len(espacio["receipts"]),
        "pedidos_por_estado": {nombre: conteo[estado] for estado, nombre in ESTADOS.items()},
        "retiros_confirmados": len(espacio["pickups"]),
        "incidencias_abiertas": sum(item["status"] == "OPEN" for item in espacio["incidents"]),
    }


@mcp.resource("almacen://specs/reglas", name="Reglas de negocio", mime_type="text/markdown")
def reglas_de_negocio() -> str:
    """Lee las reglas del almacén versionadas con el proyecto."""
    return REGLAS.read_text(encoding="utf-8")


@mcp.prompt()
def revisar_retiro(referencia: str) -> str:
    """Guía la revisión de un pedido y su retiro con la evidencia del sistema."""
    return (
        f"Revisa el pedido con referencia {referencia!r} mediante consultar_pedido. "
        "Lee el recurso almacen://specs/reglas y contrasta el estado con las reglas del retiro. "
        "Indica estado, cita, comprobante disponible y la gestión que corresponda al operador. "
        "Cita la regla que respalda cada decisión e indica los datos que faltan."
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")

# Almacén 3PL

Sistema de gestión de almacén, retiros programados y facturación para un operador logístico en Panamá. Proyecto final de Julio Gudiño, Tópicos Especiales II, UTP, 1GS-242.

La bodega recibe mercancía de varias empresas, reserva el inventario de los pedidos, prepara por corte y coordina el retiro del transportista designado por el comprador. Cada empresa consulta su operación y sus facturas en el portal. Los datos y tarifas de la demostración son ficticios.

## Iniciar la demostración

Requiere Docker Desktop en ejecución con contenedores Linux, o Docker Engine con Compose. Abre PowerShell en la carpeta `almacen-3pl` del proyecto y ejecuta:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
docker compose ps -a
```

La primera construcción descarga imágenes y dependencias. Cuando `api` y `n8n` estén saludables y `web` esté en ejecución, abre el [panel local](http://localhost:8080). El servicio `n8n-init` importa y publica los flujos y termina con código 0. Las siguientes subidas reutilizan los volúmenes de datos.

| Acceso de demostración | Usuario o dirección |
|---|---|
| Panel del operador | `operador@demo.test` |
| Portal de Distribuidora Andina | `andina@demo.test` |
| Portal de Suministros del Istmo | `istmo@demo.test` |
| Contraseña de las tres cuentas | `AlmacenDemo2026!` |
| OpenAPI | [localhost:8080/api/docs](http://localhost:8080/api/docs) |
| Flujos locales | [localhost:5678](http://localhost:5678) |
| Buzón de avisos | [localhost:8025](http://localhost:8025) |

Los campos de acceso y las claves de `.env.example` corresponden a la maqueta en el equipo local. El panel, el editor de n8n y el buzón se publican en loopback. Para una instalación comercial habría que aprovisionar cuentas y credenciales propias.

El pedido `PED-DEMO-020` de Distribuidora Andina comienza con 20 unidades reservadas sobre 100 cajas. El [guion de la demo](docs/demo-presentacion.md) recorre corte, empaque, cita, retiro, portal y factura. El proyecto registra dos palés-día en la muestra inicial. El comprobante de facturación de la demo está identificado como documento de prueba.

Al terminar la demostración puedes detener los servicios y conservar los datos con `docker compose stop`. El registro de un retiro y la emisión de su factura cambian el caso inicial. Para otra demostración desde cero puedes iniciar una copia independiente con `docker compose -p almacen-demo-2` y puertos distintos, o usar otro pedido de prueba.

## Verificaciones

Para ejecutar las pruebas Python en PowerShell con Python 3.12 o superior:

```powershell
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt httpx
$env:PYTHONPATH = Join-Path $PWD 'backend'
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

[Pruebas ejecutadas y ambiente](tests/README.md) · [Recorrido verificado en navegador](docs/evidencias/interfaz.txt) · [Verificación de integraciones](docs/evidencias/integraciones.txt) · [n8n y ejemplo de webhook](n8n/README.md) · [Herramientas MCP](mcp_almacen/README.md).

## Entregables

| Elemento | Ubicación |
|---|---|
| Objetivo, arquitectura, reglas, API y criterios | [Especificaciones](specs/) y [contrato de implementación](contrato-trabajo.md) |
| Modelo de datos | [Modelo y relaciones](specs/data-model.md) |
| Issues y trazabilidad | [Backlog](specs/backlog.md) y [registro de issues](issues/) |
| Ramas, commits y revisión equivalente a PR | [Evidencia Git](docs/evidencias/git.md) y repositorio incluido |
| AI Development Log | [Registro de decisiones y agentes](specs/ai-log.md) |
| Diagramas | [Arquitectura original, final y módulos](docs/diagramas/) |
| Presentación y demo | [PowerPoint y guion de cuatro minutos](docs/presentacion/) y [recorrido escrito](docs/demo-presentacion.md) |
| Cobertura de la guía | [Matriz de entrega](docs/cumplimiento-guia.md) y [conceptos del semestre](docs/conceptos-del-semestre.md) |

## Revisar el historial Git

En la carpeta del repositorio extraído:

```powershell
git status --short
git branch --list
git log --all --graph --oneline --decorate
git log --all --format='%h %an | %cn | %s'
```

La primera contribución conserva las palabras de Julio sobre el alcance y el historial identifica a Codex como quien las registró. Los cambios del software se atribuyen a los roles que los produjeron. Las revisiones de integración enlazan cada issue con la rama y la decisión registrada.

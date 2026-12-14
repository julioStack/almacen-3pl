from contextlib import asynccontextmanager, contextmanager
from datetime import date, datetime, timezone
from hmac import compare_digest
from typing import Annotated, Callable

from fastapi import APIRouter, Depends, FastAPI, Header, Query, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from .database import Database
from .domain import DomainError, Warehouse, utc
from .models import Client, Notification, Product, User
from .schemas import (
    AppointmentData, ClientData, IncidentData, InvoiceData, LoginData, OrderData,
    PackData, PickupData, ProductData, ReceiptData, SellerOrder, StorageData,
)
from .security import Actor, issue_token, key_digest, token_subject, valid_password
from .seed import seed
from .settings import Settings
from .views import (
    appointment_view, charge_view, client_view, fields, incident_view, invoice_view,
    movements_csv, order_view, pickup_view, product_view, receipt_view, workspace_view,
)


DUMMY_PASSWORD_HASH = f"{'0' * 32}:{'0' * 64}"


def create_app(
    database_url: str | None = None,
    clock: Callable[[], datetime] | None = None,
    seed_demo: bool | None = None,
    sample_demo: bool | None = None,
) -> FastAPI:
    settings = Settings.load(database_url, seed_demo, sample_demo)
    database = Database(settings.database_url)
    current_time = clock or (lambda: datetime.now(timezone.utc))

    def now():
        return utc(current_time())

    @asynccontextmanager
    async def lifespan(_application):
        database.initialize()
        if settings.seed_demo:
            with database.write() as session:
                seed(session, settings, now())
        try:
            yield
        finally:
            database.engine.dispose()

    application = FastAPI(
        title="Almacén 3PL", version="1.0.0", lifespan=lifespan,
        docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None,
    )
    routes = APIRouter(prefix="/api")
    bearer = HTTPBearer(auto_error=False)

    @application.exception_handler(DomainError)
    def domain_error(_request, error):
        return JSONResponse(status_code=error.status, content={"detail": error.detail})

    @application.exception_handler(IntegrityError)
    def constraint_error(_request, _error):
        return JSONResponse(status_code=409, content={"detail": "La operación entra en conflicto con los registros actuales."})

    def actor_from_user(user: User) -> Actor:
        return Actor(user.id, user.email, user.name, user.role, user.client_id)

    def authenticated(authorization: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> Actor:
        identifier = token_subject(authorization.credentials, settings.secret, now()) if authorization else None
        if identifier is None:
            raise DomainError(401, "Se necesita una sesión válida.")
        with database.read() as session:
            user = session.get(User, identifier)
            if user is None:
                raise DomainError(401, "Se necesita una sesión válida.")
            return actor_from_user(user)

    SessionUser = Annotated[Actor, Depends(authenticated)]

    def operator(actor: SessionUser) -> Actor:
        if actor.role != "OPERATOR":
            raise DomainError(403, "Esta operación corresponde al personal de bodega.")
        return actor

    Operator = Annotated[Actor, Depends(operator)]

    def automation(x_automation_key: Annotated[str, Header()] = ""):
        if not settings.automation_key or not compare_digest(key_digest(x_automation_key), key_digest(settings.automation_key)):
            raise DomainError(401, "Credencial de automatización inválida.")

    Automation = Annotated[None, Depends(automation)]

    def client_scope(actor, session, requested):
        if actor.role == "CLIENT":
            if requested is not None and requested != actor.client_id:
                raise DomainError(403, "El cliente solo puede consultar su propia operación.")
            if actor.client_id is None:
                raise DomainError(403, "La sesión no tiene una empresa asignada.")
            return actor.client_id
        if requested is not None and session.get(Client, requested) is None:
            raise DomainError(404, "Empresa cliente no encontrada.")
        return requested

    @contextmanager
    def write_as(email):
        with database.write() as session:
            yield Warehouse(session, now(), email, settings.cutoff)

    @routes.get("/health", tags=["Sistema"])
    def health():
        with database.read() as session:
            session.execute(text("SELECT 1"))
        return {"status": "ok", "database": database.engine.dialect.name}

    @routes.post("/auth/login", tags=["Acceso"])
    def login(payload: LoginData):
        with database.read() as session:
            user = session.scalar(select(User).where(User.email == payload.email.lower()))
            stored_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
            if not valid_password(payload.password, stored_hash) or user is None:
                raise DomainError(401, "Correo o contraseña incorrectos.")
            actor = actor_from_user(user)
            return {"token": issue_token(actor.id, settings.secret, now()), "user": actor.public()}

    @routes.get("/workspace", tags=["Portal"])
    def workspace(actor: SessionUser, client_id: int | None = Query(None, ge=1)):
        with database.read() as session:
            return workspace_view(session, client_scope(actor, session, client_id))

    @routes.get("/reports/movements.csv", tags=["Informes"])
    def movements(actor: SessionUser, client_id: int | None = Query(None, ge=1), from_date: date | None = None, to_date: date | None = None):
        if from_date is not None and to_date is not None and from_date > to_date:
            raise DomainError(422, "La fecha inicial no puede ser posterior a la final.")
        with database.read() as session:
            content = movements_csv(session, client_scope(actor, session, client_id), from_date, to_date)
        return Response(content="\ufeff" + content, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="movimientos.csv"'})

    @routes.post("/clients", status_code=201, tags=["Catálogo"])
    def clients(payload: ClientData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return client_view(warehouse.add_client(**payload.model_dump()))

    @routes.post("/products", status_code=201, tags=["Catálogo"])
    def products(payload: ProductData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return product_view(warehouse.add_product(**payload.model_dump()))

    @routes.post("/receipts", status_code=201, tags=["Ingresos"])
    def receipts(payload: ReceiptData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return receipt_view(warehouse.add_receipt(**payload.model_dump()))

    @routes.post("/orders", status_code=201, tags=["Pedidos"])
    def orders(payload: OrderData, actor: Operator, response: Response):
        with write_as(actor.email) as warehouse:
            order, created = warehouse.add_order(
                payload.client_id, payload.external_id, payload.buyer, payload.country,
                [(item.product_id, item.quantity) for item in payload.items],
            )
            if not created:
                response.status_code = 200
            return order_view(warehouse.session, order)

    @routes.post("/orders/{identifier}/reserve", tags=["Pedidos"])
    def reserve(identifier: int, actor: Operator):
        with write_as(actor.email) as warehouse:
            return order_view(warehouse.session, warehouse.retry_reservation(identifier))

    @routes.post("/cuts/run", tags=["Pedidos"])
    def run_cut(actor: Operator):
        with write_as(actor.email) as warehouse:
            return warehouse.run_cut()

    @routes.post("/orders/{identifier}/pack", tags=["Pedidos"])
    def pack(identifier: int, payload: PackData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return order_view(warehouse.session, warehouse.pack(identifier, payload.packages))

    @routes.post("/orders/{identifier}/appointment", tags=["Citas"])
    def appointment(identifier: int, payload: AppointmentData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return appointment_view(warehouse.appointment(identifier, payload.carrier, payload.starts_at))

    @routes.post("/orders/{identifier}/pickup", tags=["Retiros"])
    def pickup(identifier: int, payload: PickupData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return pickup_view(warehouse.pickup(identifier, payload.carrier))

    @routes.post("/incidents", status_code=201, tags=["Incidencias"])
    def incidents(payload: IncidentData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return incident_view(warehouse.add_incident(**payload.model_dump()))

    @routes.post("/incidents/{identifier}/resolve", tags=["Incidencias"])
    def resolve(identifier: int, actor: Operator):
        with write_as(actor.email) as warehouse:
            return incident_view(warehouse.resolve_incident(identifier))

    @routes.post("/billing/storage", status_code=201, tags=["Facturación"])
    def storage(payload: StorageData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return charge_view(warehouse.storage(**payload.model_dump()))

    @routes.post("/invoices", status_code=201, tags=["Facturación"])
    def invoice(payload: InvoiceData, actor: Operator):
        with write_as(actor.email) as warehouse:
            return invoice_view(warehouse.session, warehouse.invoice(**payload.model_dump()))

    @routes.post("/integrations/orders", status_code=201, tags=["Integraciones"])
    def seller_order(payload: SellerOrder, response: Response, x_seller_key: Annotated[str, Header()] = ""):
        if not x_seller_key:
            raise DomainError(401, "Credencial de vendedor inválida.")
        with write_as("integracion-ventas") as warehouse:
            session = warehouse.session
            client = session.scalar(select(Client).where(Client.seller_key_digest == key_digest(x_seller_key)))
            if client is None:
                raise DomainError(401, "Credencial de vendedor inválida.")
            sku_codes = {item.sku for item in payload.items}
            products = session.scalars(select(Product).where(Product.client_id == client.id, Product.sku.in_(sku_codes)))
            sku_map = {product.sku: product.id for product in products}
            if sku_map.keys() != sku_codes:
                raise DomainError(404, "Un SKU no pertenece al catálogo del vendedor.")
            order, created = warehouse.add_order(
                client.id, payload.external_id, payload.buyer, payload.country,
                [(sku_map[item.sku], item.quantity) for item in payload.items],
            )
            if not created:
                response.status_code = 200
            return order_view(session, order)

    @routes.post("/integrations/cuts/run", tags=["Integraciones"])
    def automation_cut(_: Automation):
        with write_as("n8n-corte") as warehouse:
            return warehouse.run_cut()

    @routes.get("/integrations/notifications", tags=["Integraciones"])
    def pending_notifications(_: Automation):
        with database.read() as session:
            pending = session.scalars(select(Notification).where(Notification.sent_at.is_(None)).order_by(Notification.id).limit(50))
            return [fields(row, "id", "to", "subject", "body") for row in pending]

    @routes.post("/integrations/notifications/{identifier}/sent", tags=["Integraciones"])
    def sent_notification(identifier: int, _: Automation):
        with database.write() as session:
            notification = session.get(Notification, identifier)
            if notification is None:
                raise DomainError(404, "Aviso no encontrado.")
            if notification.sent_at is None:
                notification.sent_at = now()
            return fields(notification, "id", "sent_at")

    application.include_router(routes)
    application.state.database = database
    return application


app = create_app()

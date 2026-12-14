from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import (
    Appointment, AuditEvent, Client, Incident, Invoice, Notification, OrderLine,
    Pickup, Product, Receipt, ServiceCharge, ShipmentOrder, StockMovement, Tariff,
)


PANAMA = ZoneInfo("America/Panama")
ONE_HOUR = timedelta(hours=1)
DEFAULT_RATES = {"RECEIPT": 500, "STORAGE": 300, "PACKING": 400, "OUTBOUND": 300}
SERVICE_NAMES = {
    "RECEIPT": "Recepción de mercancía",
    "STORAGE": "Almacenaje por palé-día",
    "PACKING": "Preparación y empaque",
    "OUTBOUND": "Manejo de salida",
}


class DomainError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


def utc(instant: datetime) -> datetime:
    if instant.tzinfo is None:
        # SQLite recupera sus columnas DateTime sin el desplazamiento UTC.
        return instant.replace(tzinfo=timezone.utc)
    return instant.astimezone(timezone.utc)


def cut_date_for(instant: datetime, cutoff: time = time(15)) -> date:
    local = utc(instant).astimezone(PANAMA)
    if local.time() < cutoff:
        return local.date()
    return local.date() + timedelta(days=1)


def amount_cents(quantity: int, unit_cents: int) -> int:
    return quantity * unit_cents


def order_items(session: Session, order_id: int) -> list[OrderLine]:
    return list(session.scalars(select(OrderLine).where(OrderLine.order_id == order_id).order_by(OrderLine.product_id)))


class Warehouse:
    def __init__(self, session: Session, instant: datetime, actor: str, cutoff: time):
        self.session = session
        self.now = utc(instant)
        self.actor = actor
        self.cutoff = cutoff

    def client(self, client_id: int) -> Client:
        client = self.session.get(Client, client_id)
        if client is None:
            raise DomainError(404, "Empresa cliente no encontrada.")
        return client

    def product(self, client_id: int, product_id: int) -> Product:
        product = self.session.get(Product, product_id)
        if product is None or product.client_id != client_id:
            raise DomainError(404, "Producto no encontrado para esta empresa.")
        return product

    def order(self, order_id: int) -> ShipmentOrder:
        order = self.session.get(ShipmentOrder, order_id)
        if order is None:
            raise DomainError(404, "Pedido no encontrado.")
        return order

    def audit(self, client_id: int, event: str, detail: str, order_id: int | None = None):
        self.session.add(AuditEvent(
            client_id=client_id, order_id=order_id, event=event, detail=detail,
            actor=self.actor, occurred_at=self.now,
        ))

    def notify(self, client: Client, subject: str, body: str):
        self.session.add(Notification(
            client_id=client.id, to=client.email, subject=subject, body=body, created_at=self.now,
        ))

    def add_client(self, code: str, name: str, email: str) -> Client:
        duplicate = self.session.scalar(select(Client.id).where(Client.code == code))
        if duplicate is not None:
            raise DomainError(409, "El código de empresa ya existe.")
        client = Client(code=code, name=name, email=email.lower())
        self.session.add(client)
        self.session.flush()
        self.session.add_all(Tariff(client_id=client.id, code=key, unit_cents=rate) for key, rate in DEFAULT_RATES.items())
        self.audit(client.id, "CLIENT_CREATED", f"Empresa {client.name} registrada.")
        return client

    def add_product(self, client_id: int, sku: str, name: str) -> Product:
        self.client(client_id)
        duplicate = self.session.scalar(select(Product.id).where(Product.client_id == client_id, Product.sku == sku))
        if duplicate is not None:
            raise DomainError(409, "Este SKU ya existe en el catálogo de la empresa.")
        product = Product(client_id=client_id, sku=sku, name=name, physical=0, reserved=0)
        self.session.add(product)
        self.session.flush()
        self.audit(client_id, "PRODUCT_CREATED", f"Producto {sku} registrado.")
        return product

    def charge(self, client_id: int, code: str, reference: str, quantity: int) -> ServiceCharge:
        tariff = self.session.get(Tariff, (client_id, code))
        if tariff is None:
            raise DomainError(409, "No hay una tarifa configurada para el servicio.")
        charge = ServiceCharge(
            client_id=client_id, code=code, reference=reference, quantity=quantity,
            unit_cents=tariff.unit_cents, period=self.now.astimezone(PANAMA).strftime("%Y-%m"),
            occurred_at=self.now,
        )
        self.session.add(charge)
        self.session.flush()
        return charge

    def add_receipt(self, client_id: int, product_id: int, reference: str, expected: int, accepted: int, damaged: int) -> Receipt:
        client = self.client(client_id)
        product = self.product(client_id, product_id)
        duplicate = self.session.scalar(select(Receipt.id).where(Receipt.client_id == client_id, Receipt.reference == reference))
        if duplicate is not None:
            raise DomainError(409, "La referencia del ingreso ya fue registrada para este cliente.")

        receipt = Receipt(
            client_id=client_id, product_id=product_id, reference=reference, expected=expected,
            accepted=accepted, damaged=damaged, occurred_at=self.now,
        )
        self.session.add(receipt)
        if accepted:
            product.physical += accepted
            self.session.add(StockMovement(
                client_id=client_id, product_id=product_id, kind="IN", quantity=accepted,
                reference=reference, occurred_at=self.now,
            ))
        if accepted + damaged != expected or damaged:
            self.add_incident(
                client_id, None, "RECEIPT_DISCREPANCY",
                f"{reference}: {expected} esperadas, {accepted} aceptadas y {damaged} dañadas.",
            )
        self.charge(client_id, "RECEIPT", reference, 1)
        detail = f"Ingreso {reference}: {accepted} unidades de {product.sku} aceptadas."
        self.audit(client_id, "RECEIPT_REGISTERED", detail)
        self.notify(client, "Ingreso registrado", detail)
        return receipt

    def add_order(self, client_id: int, external_id: str, buyer: str, country: str, items: list[tuple[int, int]]):
        client = self.client(client_id)
        if len({identifier for identifier, _ in items}) != len(items):
            raise DomainError(422, "Cada producto debe aparecer una sola vez en el pedido.")
        existing = self.session.scalar(select(ShipmentOrder).where(
            ShipmentOrder.client_id == client_id, ShipmentOrder.external_id == external_id,
        ))
        if existing is not None:
            stored_items = [(line.product_id, line.quantity) for line in order_items(self.session, existing.id)]
            if existing.buyer != buyer or existing.country != country or stored_items != sorted(items):
                raise DomainError(409, "La referencia ya identifica un pedido con datos distintos.")
            return existing, False

        allocations = [(self.product(client_id, product_id), qty) for product_id, qty in items]
        order = ShipmentOrder(
            client_id=client_id, external_id=external_id, buyer=buyer, country=country,
            status="PENDING_STOCK", created_at=self.now, cut_date=cut_date_for(self.now, self.cutoff),
        )
        self.session.add(order)
        self.session.flush()
        self.session.add_all(OrderLine(order_id=order.id, product_id=product.id, quantity=qty) for product, qty in allocations)
        self.audit(client_id, "ORDER_RECEIVED", f"Pedido {external_id} recibido para {buyer}.", order.id)
        shortage = self._reserve(order, allocations)
        if shortage:
            detail = f"Pedido {external_id} pendiente de inventario: {shortage}."
            self.add_incident(client_id, order.id, "STOCK_SHORTAGE", detail)
            self.notify(client, "Pedido pendiente de inventario", detail)
        return order, True

    def _reserve(self, order: ShipmentOrder, allocations: list[tuple[Product, int]]) -> str | None:
        missing = [f"{product.sku} requiere {qty} y hay {product.available} disponibles" for product, qty in allocations if product.available < qty]
        if missing:
            return ", ".join(missing)
        for product, qty in allocations:
            product.reserved += qty
        order.status = "RESERVED"
        order.cut_date = cut_date_for(self.now, self.cutoff)
        self.audit(order.client_id, "STOCK_RESERVED", f"Unidades reservadas para {order.external_id}.", order.id)
        return None

    def retry_reservation(self, order_id: int) -> ShipmentOrder:
        order = self.order(order_id)
        if order.status != "PENDING_STOCK":
            raise DomainError(409, "Solo puede reintentarse un pedido pendiente de inventario.")
        allocations = [(self.product(order.client_id, line.product_id), line.quantity) for line in order_items(self.session, order.id)]
        shortage = self._reserve(order, allocations)
        if shortage:
            raise DomainError(409, f"Inventario insuficiente: {shortage}.")
        incidents = self.session.scalars(select(Incident).where(
            Incident.order_id == order_id, Incident.kind == "STOCK_SHORTAGE", Incident.status == "OPEN",
        ))
        for incident in incidents:
            self.resolve_incident(incident.id)
        return order

    def run_cut(self) -> dict:
        today = self.now.astimezone(PANAMA).date()
        orders = list(self.session.scalars(select(ShipmentOrder).where(
            ShipmentOrder.status == "RESERVED", ShipmentOrder.cut_date <= today,
        ).order_by(ShipmentOrder.id)))
        for order in orders:
            order.status = "IN_PREPARATION"
            self.audit(order.client_id, "CUT_PROCESSED", f"Pedido {order.external_id} en la lista de preparación del {today}.", order.id)
        return {"processed": len(orders), "date": today.isoformat(), "order_ids": [order.id for order in orders]}

    def pack(self, order_id: int, packages: int) -> ShipmentOrder:
        order = self.order(order_id)
        if order.status != "IN_PREPARATION":
            raise DomainError(409, "El pedido debe estar en preparación para registrar el empaque.")
        client = self.client(order.client_id)
        order.status = "READY"
        order.packages = packages
        order.packed_at = self.now
        self.charge(client.id, "PACKING", order.external_id, 1)
        self.audit(client.id, "ORDER_PACKED", f"{order.external_id} preparado en {packages} bultos.", order.id)
        self.notify(client, "Pedido listo para retiro", f"El pedido {order.external_id} está listo con {packages} bultos.")
        return order

    def appointment(self, order_id: int, carrier: str, starts_at: datetime) -> Appointment:
        order = self.order(order_id)
        if order.status not in {"RESERVED", "IN_PREPARATION", "READY"}:
            raise DomainError(409, "La cita requiere una orden reservada y pendiente de retiro.")
        try:
            start = utc(starts_at)
            local = start.astimezone(PANAMA)
        except (ValueError, OverflowError) as exc:
            raise DomainError(422, "La fecha de la cita no está en el intervalo permitido.") from exc
        if local.minute or local.second or local.microsecond:
            raise DomainError(422, "La cita debe comenzar en una hora exacta de Panamá.")
        if start <= self.now and self.now - start >= ONE_HOUR:
            raise DomainError(409, "La franja de retiro ya terminó.")
        if local.date() < order.cut_date:
            raise DomainError(409, "La cita no puede ser anterior a la fecha de corte del pedido.")
        cutoff_start = datetime.combine(order.cut_date, self.cutoff, tzinfo=PANAMA)
        if order.status == "RESERVED" and local < cutoff_start:
            raise DomainError(409, "La cita debe comenzar después del corte que libera la preparación.")

        current = self.session.scalar(select(Appointment).where(Appointment.order_id == order.id))
        occupying = self.session.scalar(select(Appointment).where(Appointment.starts_at == start))
        if occupying is not None and occupying.order_id != order.id:
            raise DomainError(409, "La franja ya está ocupada.")
        if current is not None and utc(current.starts_at) == start and current.carrier.casefold() == carrier.casefold():
            return current

        change = current is not None
        previous = utc(current.starts_at).astimezone(PANAMA).strftime("%d/%m/%Y %H:%M") if change else None
        if current is None:
            current = Appointment(order_id=order.id, carrier=carrier, starts_at=start, status="CONFIRMED")
            self.session.add(current)
        else:
            current.carrier = carrier
            current.starts_at = start
        self.session.flush()

        subject = "Cita de retiro reprogramada" if change else "Cita de retiro confirmada"
        detail = f"{order.external_id}: {carrier}, {local:%d/%m/%Y %H:%M} en hora de Panamá."
        if previous:
            detail += f" Franja anterior: {previous}."
        self.audit(order.client_id, "APPOINTMENT_RESCHEDULED" if change else "APPOINTMENT_CONFIRMED", detail, order.id)
        self.notify(self.client(order.client_id), subject, detail)
        return current

    def pickup(self, order_id: int, carrier: str) -> Pickup:
        order = self.order(order_id)
        if order.status == "PICKED_UP":
            previous = self.session.scalar(select(Pickup).where(Pickup.order_id == order_id))
            if previous is not None and previous.carrier.casefold() == carrier.casefold():
                return previous
            raise DomainError(409, "El pedido ya fue retirado.")
        appointment = self.session.scalar(select(Appointment).where(Appointment.order_id == order_id))
        if order.status != "READY" or appointment is None or appointment.status != "CONFIRMED":
            raise DomainError(409, "El retiro requiere un pedido listo y una cita confirmada.")
        if appointment.carrier.casefold() != carrier.casefold():
            raise DomainError(409, "El transportista no coincide con el designado.")
        elapsed = self.now - utc(appointment.starts_at)
        if not timedelta(0) <= elapsed < ONE_HOUR:
            raise DomainError(409, "El retiro debe registrarse durante su cita.")

        for line in order_items(self.session, order.id):
            product = self.product(order.client_id, line.product_id)
            product.physical -= line.quantity
            product.reserved -= line.quantity
            self.session.add(StockMovement(
                client_id=order.client_id, product_id=product.id, kind="OUT", quantity=line.quantity,
                reference=order.external_id, occurred_at=self.now,
            ))
        pickup = Pickup(order_id=order.id, carrier=appointment.carrier, packages=order.packages, occurred_at=self.now)
        self.session.add(pickup)
        appointment.status = "COMPLETED"
        order.status = "PICKED_UP"
        order.dispatched_at = self.now
        self.charge(order.client_id, "OUTBOUND", order.external_id, 1)
        detail = f"{order.external_id}: {pickup.packages} bultos entregados a {pickup.carrier}."
        self.audit(order.client_id, "ORDER_PICKED_UP", detail, order.id)
        self.notify(self.client(order.client_id), "Retiro confirmado", detail)
        return pickup

    def add_incident(self, client_id: int, order_id: int | None, kind: str, detail: str) -> Incident:
        self.client(client_id)
        if order_id is not None and self.order(order_id).client_id != client_id:
            raise DomainError(404, "Pedido no encontrado para esta empresa.")
        incident = Incident(
            client_id=client_id, order_id=order_id, kind=kind, detail=detail,
            status="OPEN", created_at=self.now,
        )
        self.session.add(incident)
        self.session.flush()
        self.audit(client_id, "INCIDENT_OPENED", detail, order_id)
        return incident

    def resolve_incident(self, identifier: int) -> Incident:
        incident = self.session.get(Incident, identifier)
        if incident is None:
            raise DomainError(404, "Incidencia no encontrada.")
        if incident.status == "OPEN":
            incident.status = "RESOLVED"
            incident.resolved_at = self.now
            self.audit(incident.client_id, "INCIDENT_RESOLVED", f"Incidencia {incident.id} resuelta.", incident.order_id)
        return incident

    def storage(self, client_id: int, reference: str, pallet_days: int) -> ServiceCharge:
        self.client(client_id)
        existing = self.session.scalar(select(ServiceCharge).where(
            ServiceCharge.client_id == client_id, ServiceCharge.code == "STORAGE", ServiceCharge.reference == reference,
        ))
        if existing is not None:
            if existing.quantity == pallet_days:
                return existing
            raise DomainError(409, "La referencia de almacenaje ya tiene otra cantidad.")
        charge = self.charge(client_id, "STORAGE", reference, pallet_days)
        self.audit(client_id, "STORAGE_RECORDED", f"{pallet_days} palés-día registrados con referencia {reference}.")
        return charge

    def invoice(self, client_id: int, period: str) -> Invoice:
        self.client(client_id)
        charges = list(self.session.scalars(select(ServiceCharge).where(
            ServiceCharge.client_id == client_id, ServiceCharge.period == period, ServiceCharge.invoice_id.is_(None),
        ).order_by(ServiceCharge.id)))
        if not charges:
            raise DomainError(409, "El cliente no tiene cargos pendientes para ese período.")
        total = sum(amount_cents(charge.quantity, charge.unit_cents) for charge in charges)
        invoice = Invoice(client_id=client_id, period=period, total_cents=total, issued_at=self.now)
        self.session.add(invoice)
        self.session.flush()
        for charge in charges:
            charge.invoice_id = invoice.id
        self.audit(client_id, "INVOICE_ISSUED", f"Factura de demostración {invoice.id} emitida para {period}.")
        return invoice

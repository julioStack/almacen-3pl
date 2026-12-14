import csv
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from io import StringIO

from sqlalchemy import select

from .domain import PANAMA, SERVICE_NAMES, amount_cents, order_items, utc
from .models import (
    Appointment, AuditEvent, Client, Incident, Invoice, OrderLine, Pickup, Product,
    Receipt, ServiceCharge, ShipmentOrder, StockMovement, Tariff,
)


def fields(row, *names):
    result = {}
    for name in names:
        value = getattr(row, name)
        if isinstance(value, datetime):
            value = utc(value).isoformat()
        elif isinstance(value, date):
            value = value.isoformat()
        result[name] = value
    return result


def client_view(row):
    return fields(row, "id", "name", "code", "email")


def product_view(row):
    return fields(row, "id", "client_id", "sku", "name", "physical", "reserved", "available")


def receipt_view(row):
    return fields(row, "id", "client_id", "product_id", "reference", "expected", "accepted", "damaged", "occurred_at")


def order_view(session, row, items=None):
    payload = fields(row, "id", "client_id", "external_id", "buyer", "country", "status", "created_at", "cut_date", "packages", "packed_at", "dispatched_at")
    payload["picked_up_at"] = payload.pop("dispatched_at")
    lines = order_items(session, row.id) if items is None else items
    payload["items"] = [fields(line, "product_id", "quantity") for line in lines]
    return payload


def appointment_view(row):
    return fields(row, "id", "order_id", "carrier", "starts_at", "status")


def pickup_view(row):
    return {**fields(row, "id", "order_id", "carrier", "packages", "occurred_at"), "proof": f"SAL-{row.id:06d}"}


def incident_view(row):
    return fields(row, "id", "client_id", "order_id", "kind", "detail", "status", "created_at", "resolved_at")


def event_view(row):
    return fields(row, "id", "client_id", "order_id", "event", "detail", "actor", "occurred_at")


def charge_view(row):
    return {
        **fields(row, "id", "client_id", "code", "reference", "quantity", "unit_cents", "period", "occurred_at"),
        "description": SERVICE_NAMES[row.code], "total_cents": amount_cents(row.quantity, row.unit_cents),
    }


def invoice_view(session, row, charges=None):
    if charges is None:
        charges = session.scalars(select(ServiceCharge).where(ServiceCharge.invoice_id == row.id).order_by(ServiceCharge.id))
    groups = defaultdict(list)
    for charge in charges:
        groups[(charge.code, charge.unit_cents)].append(charge)
    lines = []
    for (code, unit_cents), group in groups.items():
        quantity = sum(charge.quantity for charge in group)
        lines.append({
            "code": code, "description": SERVICE_NAMES[code], "quantity": quantity,
            "unit_cents": unit_cents, "total_cents": amount_cents(quantity, unit_cents),
            "references": [charge.reference for charge in group],
        })
    return {**fields(row, "id", "client_id", "period", "total_cents", "issued_at"), "number": f"FAC-{row.id:06d}", "lines": lines}


def movement_view(row):
    return fields(row, "id", "client_id", "product_id", "kind", "quantity", "reference", "occurred_at")


def workspace_view(session, client_id):
    def scoped(model, column):
        query = select(model)
        if client_id is not None:
            query = query.where(column == client_id)
        return query

    def by_client(model):
        return session.scalars(scoped(model, model.client_id).order_by(model.id.desc()))

    orders = list(by_client(ShipmentOrder))
    invoices = list(by_client(Invoice))
    order_ids = scoped(ShipmentOrder.id, ShipmentOrder.client_id)
    invoice_ids = scoped(Invoice.id, Invoice.client_id)
    items_by_order = defaultdict(list)
    for line in session.scalars(select(OrderLine).where(OrderLine.order_id.in_(order_ids)).order_by(OrderLine.product_id)):
        items_by_order[line.order_id].append(line)
    charges_by_invoice = defaultdict(list)
    for charge in session.scalars(select(ServiceCharge).where(ServiceCharge.invoice_id.in_(invoice_ids)).order_by(ServiceCharge.id)):
        charges_by_invoice[charge.invoice_id].append(charge)

    appointments = session.scalars(select(Appointment).where(Appointment.order_id.in_(order_ids)).order_by(Appointment.id.desc()))
    pickups = session.scalars(select(Pickup).where(Pickup.order_id.in_(order_ids)).order_by(Pickup.id.desc()))
    pending_charges = session.scalars(scoped(ServiceCharge, ServiceCharge.client_id).where(ServiceCharge.invoice_id.is_(None)).order_by(ServiceCharge.id.desc()))
    tariffs = session.scalars(scoped(Tariff, Tariff.client_id).order_by(Tariff.client_id, Tariff.code))
    return {
        "clients": [client_view(row) for row in session.scalars(scoped(Client, Client.id).order_by(Client.id))],
        "products": [product_view(row) for row in by_client(Product)],
        "receipts": [receipt_view(row) for row in by_client(Receipt)],
        "orders": [order_view(session, row, items_by_order[row.id]) for row in orders],
        "appointments": [appointment_view(row) for row in appointments],
        "pickups": [pickup_view(row) for row in pickups],
        "incidents": [incident_view(row) for row in by_client(Incident)],
        "events": [event_view(row) for row in by_client(AuditEvent)],
        "invoices": [invoice_view(session, row, charges_by_invoice[row.id]) for row in invoices],
        "movements": [movement_view(row) for row in by_client(StockMovement)],
        "tariffs": [{**fields(row, "client_id", "code", "unit_cents"), "description": SERVICE_NAMES[row.code]} for row in tariffs],
        "pending_charges": [charge_view(row) for row in pending_charges],
    }


def movements_csv(session, client_id, from_date, to_date):
    movement = StockMovement
    query = select(movement, Client.code, Product.sku).join(Client, movement.client_id == Client.id).join(Product, movement.product_id == Product.id)
    if client_id is not None:
        query = query.where(movement.client_id == client_id)
    if from_date is not None:
        query = query.where(movement.occurred_at >= utc(datetime.combine(from_date, time.min, tzinfo=PANAMA)))
    if to_date is not None and to_date != date.max:
        query = query.where(movement.occurred_at < utc(datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=PANAMA)))

    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("fecha_panama", "cliente", "sku", "movimiento", "cantidad", "referencia"))
    for row, client_code, sku in session.execute(query.order_by(movement.occurred_at, movement.id)):
        writer.writerow((
            utc(row.occurred_at).astimezone(PANAMA).isoformat(),
            csv_text(client_code), csv_text(sku), "INGRESO" if row.kind == "IN" else "SALIDA",
            row.quantity, csv_text(row.reference),
        ))
    return output.getvalue()


def csv_text(value: str) -> str:
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value

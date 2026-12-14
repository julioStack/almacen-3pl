from datetime import datetime, time

from sqlalchemy import select

from .domain import PANAMA, Warehouse
from .models import Client, Product, Receipt, ShipmentOrder, Tariff, User
from .security import hash_password, key_digest


DEMO_PASSWORD = "AlmacenDemo2026!"


def seed(session, settings, instant):
    warehouse = Warehouse(session, instant, "seed-demo", settings.cutoff)
    operator = session.scalar(select(User.id).where(User.email == "operador@demo.test"))
    if operator is None:
        session.add(User(email="operador@demo.test", name="Operación de bodega", role="OPERATOR", password_hash=hash_password(DEMO_PASSWORD)))

    clientele = (
        ("ANDINA", "Distribuidora Andina", "andina@demo.test", settings.seller_key_andina, "AND-CAJA", "Caja de insumos Andina"),
        ("ISTMO", "Suministros del Istmo", "istmo@demo.test", settings.seller_key_istmo, "IST-CAJA", "Caja de suministros Istmo"),
    )
    for code, name, email, seller_key, sku, product_name in clientele:
        client = session.scalar(select(Client).where(Client.code == code))
        if client is None:
            client = warehouse.add_client(code, name, email)
            if code == "ISTMO":
                session.get(Tariff, (client.id, "RECEIPT")).unit_cents = 650
        client.seller_key_digest = key_digest(seller_key) if seller_key else None
        if session.scalar(select(User.id).where(User.email == email)) is None:
            session.add(User(email=email, name=name, role="CLIENT", client_id=client.id, password_hash=hash_password(DEMO_PASSWORD)))

        product = session.scalar(select(Product).where(Product.client_id == client.id, Product.sku == sku))
        if product is None:
            product = warehouse.add_product(client.id, sku, product_name)
        if settings.sample_demo:
            seed_sample(warehouse, client, product)


def seed_sample(warehouse, client, product):
    session = warehouse.session
    local_now = warehouse.now.astimezone(PANAMA)
    earlier = min(local_now, datetime.combine(local_now.date(), time(9), tzinfo=PANAMA))
    sample = Warehouse(session, earlier, "seed-demo", warehouse.cutoff)
    if client.code == "ANDINA":
        reference, amount = "REC-DEMO-100", 100
    else:
        reference, amount = "REC-ISTMO-060", 60
    if session.scalar(select(Receipt.id).where(Receipt.client_id == client.id, Receipt.reference == reference)) is None:
        sample.add_receipt(client.id, product.id, reference, amount, amount, 0)
    if client.code != "ANDINA":
        return
    if session.scalar(select(ShipmentOrder.id).where(
        ShipmentOrder.client_id == client.id, ShipmentOrder.external_id == "PED-DEMO-020",
    )) is None:
        sample.add_order(client.id, "PED-DEMO-020", "Farmacia Central", "Costa Rica", [(product.id, 20)])
    sample.storage(client.id, "ALM-DEMO-002", 2)

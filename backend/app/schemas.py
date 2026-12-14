from datetime import datetime
from typing import Annotated, Optional

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Reference = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
Qty = Annotated[int, Field(strict=True, ge=1, le=1_000_000)]
ZeroQty = Annotated[int, Field(strict=True, ge=0, le=1_000_000)]
Identifier = Annotated[int, Field(strict=True, ge=1, le=2_147_483_647)]
Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50, to_upper=True)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginData(Payload):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class ClientData(Payload):
    name: Name
    code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9-]{1,30}$")]
    email: Email


class ProductData(Payload):
    client_id: Identifier
    sku: Sku
    name: Name


class ReceiptData(Payload):
    client_id: Identifier
    product_id: Identifier
    reference: Reference
    expected: Qty
    accepted: ZeroQty
    damaged: ZeroQty


class OrderItem(Payload):
    product_id: Identifier
    quantity: Qty


class SellerItem(Payload):
    sku: Sku
    quantity: Qty


class OrderData(Payload):
    client_id: Identifier
    external_id: Reference
    buyer: Name
    country: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=70)]
    items: Annotated[list[OrderItem], Field(min_length=1, max_length=100)]


class SellerOrder(Payload):
    external_id: Reference
    buyer: Name
    country: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=70)]
    items: Annotated[list[SellerItem], Field(min_length=1, max_length=100)]


class PackData(Payload):
    packages: Qty


class AppointmentData(Payload):
    carrier: Name
    starts_at: AwareDatetime


class PickupData(Payload):
    carrier: Name


class IncidentData(Payload):
    client_id: Identifier
    order_id: Optional[Identifier] = None
    kind: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    detail: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]


class StorageData(Payload):
    client_id: Identifier
    reference: Reference
    pallet_days: Qty


class InvoiceData(Payload):
    client_id: Identifier
    period: Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]

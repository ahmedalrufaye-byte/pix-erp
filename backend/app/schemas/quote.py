import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.quote import QuoteStatus


class QuoteItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")


class QuoteCreate(BaseModel):
    branch_id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    discount: Decimal = Decimal("0")
    valid_until: Optional[datetime] = None
    items: list[QuoteItemCreate]


class QuoteItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    total: Decimal

    class Config:
        from_attributes = True


class QuoteOut(BaseModel):
    id: uuid.UUID
    number: str
    branch_id: uuid.UUID
    customer_id: Optional[uuid.UUID]
    status: QuoteStatus
    subtotal: Decimal
    discount: Decimal
    tax_total: Decimal
    total: Decimal
    valid_until: Optional[datetime]
    converted_invoice_id: Optional[uuid.UUID]
    created_at: datetime
    items: list[QuoteItemOut]

    class Config:
        from_attributes = True


class QuoteConvertRequest(BaseModel):
    warehouse_id: uuid.UUID
    payment_method: str = "CASH"

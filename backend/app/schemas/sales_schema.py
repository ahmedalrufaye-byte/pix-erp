import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.sales import InvoiceStatus, PaymentMethod, SalesReturnStatus


class InvoiceItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")
    discount_percent: Decimal = Decimal("0")
    description: Optional[str] = None


class InvoiceCreate(BaseModel):
    branch_id: uuid.UUID
    warehouse_id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    payment_method: PaymentMethod = PaymentMethod.CASH
    discount: Decimal = Decimal("0")
    issue_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None
    currency: str = "IQD"
    exchange_rate: Decimal = Decimal("1")
    items: list[InvoiceItemCreate]


class InvoiceItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    description: Optional[str]
    total: Decimal

    class Config:
        from_attributes = True


class InvoiceOut(BaseModel):
    id: uuid.UUID
    number: str
    branch_id: uuid.UUID
    customer_id: Optional[uuid.UUID]
    status: InvoiceStatus
    payment_method: PaymentMethod
    subtotal: Decimal
    discount: Decimal
    tax_total: Decimal
    total: Decimal
    paid_amount: Decimal
    issue_date: datetime
    due_date: Optional[datetime]
    notes: Optional[str]
    currency: str
    exchange_rate: Decimal
    items: list[InvoiceItemOut]

    class Config:
        from_attributes = True


class SalesReturnItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    reason: Optional[str] = None


class InvoicePaymentCreate(BaseModel):
    amount: Decimal
    payment_method: PaymentMethod = PaymentMethod.CASH


class InvoicePaymentOut(BaseModel):
    id: uuid.UUID
    invoice_id: uuid.UUID
    amount: Decimal
    payment_method: PaymentMethod
    paid_at: datetime

    class Config:
        from_attributes = True


class SalesReturnCreate(BaseModel):
    invoice_id: uuid.UUID
    warehouse_id: uuid.UUID
    reason: Optional[str] = None
    items: list[SalesReturnItemCreate]


class SalesReturnItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    total: Decimal
    reason: Optional[str] = None

    class Config:
        from_attributes = True


class SalesReturnOut(BaseModel):
    id: uuid.UUID
    number: str
    invoice_id: uuid.UUID
    branch_id: uuid.UUID
    warehouse_id: uuid.UUID
    status: SalesReturnStatus
    total: Decimal
    reason: Optional[str]
    created_at: datetime
    items: list[SalesReturnItemOut]

    class Config:
        from_attributes = True

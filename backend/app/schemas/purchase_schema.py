import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.purchase import PurchaseOrderStatus, PurchaseReturnStatus


class PurchaseOrderItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: Decimal
    unit_cost: Decimal
    description: Optional[str] = None


class PurchaseOrderCreate(BaseModel):
    branch_id: uuid.UUID
    warehouse_id: uuid.UUID
    supplier_id: uuid.UUID
    discount: Decimal = Decimal("0")
    shipping: Decimal = Decimal("0")
    note: Optional[str] = None
    order_date: Optional[datetime] = None
    receive_immediately: bool = False
    pay_immediately: bool = False
    payment_method: str = "CASH"
    payment_amount: Optional[Decimal] = None
    items: list[PurchaseOrderItemCreate]


class PurchaseOrderItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: Decimal
    unit_cost: Decimal
    description: Optional[str]
    total: Decimal

    class Config:
        from_attributes = True


class PurchaseOrderOut(BaseModel):
    id: uuid.UUID
    number: str
    branch_id: uuid.UUID
    warehouse_id: uuid.UUID
    supplier_id: uuid.UUID
    status: PurchaseOrderStatus
    subtotal: Decimal
    discount: Decimal
    shipping: Decimal
    total: Decimal
    note: Optional[str]
    order_date: datetime
    received_at: Optional[datetime]
    items: list[PurchaseOrderItemOut]

    class Config:
        from_attributes = True


class SupplierCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None


class SupplierOut(SupplierCreate):
    id: uuid.UUID
    balance: Decimal
    is_active: bool

    class Config:
        from_attributes = True


class SupplierPaymentCreate(BaseModel):
    branch_id: uuid.UUID
    amount: Decimal
    payment_method: str = "CASH"
    note: Optional[str] = None


class SupplierPaymentOut(BaseModel):
    id: uuid.UUID
    supplier_id: uuid.UUID
    branch_id: uuid.UUID
    amount: Decimal
    payment_method: str
    note: Optional[str]
    paid_at: datetime

    class Config:
        from_attributes = True


class PurchaseReturnItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: Decimal
    unit_cost: Decimal
    reason: Optional[str] = None


class PurchaseReturnCreate(BaseModel):
    purchase_order_id: Optional[uuid.UUID] = None
    warehouse_id: uuid.UUID
    supplier_id: uuid.UUID
    reason: Optional[str] = None
    items: list[PurchaseReturnItemCreate]


class PurchaseReturnItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: Decimal
    unit_cost: Decimal
    total: Decimal
    reason: Optional[str] = None

    class Config:
        from_attributes = True


class PurchaseReturnOut(BaseModel):
    id: uuid.UUID
    number: str
    branch_id: uuid.UUID
    warehouse_id: uuid.UUID
    supplier_id: uuid.UUID
    status: PurchaseReturnStatus
    total: Decimal
    reason: Optional[str]
    created_at: datetime
    items: list[PurchaseReturnItemOut]

    class Config:
        from_attributes = True

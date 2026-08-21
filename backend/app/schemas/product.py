import uuid
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel


class ProductCreate(BaseModel):
    name: str
    sku: str
    barcode: Optional[str] = None
    category_id: Optional[uuid.UUID] = None
    unit_id: Optional[uuid.UUID] = None
    primary_supplier_id: Optional[uuid.UUID] = None
    weight: Optional[Decimal] = None
    sell_price: Decimal
    cost_price: Decimal
    tax_rate: Decimal = Decimal("0")
    reorder_point: int = 0
    image_url: Optional[str] = None
    description: Optional[str] = None


class ProductOutFull(BaseModel):
    """نسخة كاملة تتضمن سعر التكلفة - فقط للمدير العام/المحاسب/سوبر أدمن"""

    id: uuid.UUID
    name: str
    sku: str
    barcode: Optional[str]
    sell_price: Decimal
    cost_price: Decimal
    tax_rate: Decimal
    reorder_point: int
    is_active: bool

    class Config:
        from_attributes = True


class ProductOutSales(BaseModel):
    """
    نسخة مبسّطة بدون سعر التكلفة أو هامش الربح - لموظفي المبيعات ومدراء الفروع
    (تحقيقًا لبند "حماية سعر التكلفة" في المواصفات)
    """

    id: uuid.UUID
    name: str
    sku: str
    barcode: Optional[str]
    sell_price: Decimal
    tax_rate: Decimal
    is_active: bool

    class Config:
        from_attributes = True

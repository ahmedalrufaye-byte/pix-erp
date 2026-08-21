import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.inventory import StockMovementType


class StockMovementCreate(BaseModel):
    product_id: uuid.UUID
    warehouse_id: uuid.UUID
    type: StockMovementType
    quantity: Decimal
    unit_cost: Decimal = Decimal("0")


class StockMovementOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    warehouse_id: uuid.UUID
    type: StockMovementType
    quantity: Decimal
    unit_cost: Decimal
    balance_before: Decimal
    balance_after: Decimal
    created_at: datetime

    class Config:
        from_attributes = True


class StockLevelOut(BaseModel):
    product_id: uuid.UUID
    warehouse_id: uuid.UUID
    quantity: Decimal

    class Config:
        from_attributes = True


class StockCountLine(BaseModel):
    product_id: uuid.UUID
    counted_quantity: Decimal


class StockCountRequest(BaseModel):
    """طلب اعتماد جرد: يقارن الكمية المعدودة بالنظام وينشئ تسويات تلقائيًا للفروقات"""
    warehouse_id: uuid.UUID
    lines: list[StockCountLine]

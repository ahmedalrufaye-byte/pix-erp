import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class CustomerCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    address: Optional[str] = None
    governorate: Optional[str] = None
    credit_limit: Decimal = Decimal("0")
    notes: Optional[str] = None


class CustomerOut(CustomerCreate):
    id: uuid.UUID
    balance: Decimal
    created_at: datetime

    class Config:
        from_attributes = True

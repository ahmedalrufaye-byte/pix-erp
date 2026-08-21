import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.cashbox import CashTransactionType


class CashboxOut(BaseModel):
    id: uuid.UUID
    branch_id: uuid.UUID
    balance: Decimal

    class Config:
        from_attributes = True


class CashTransactionCreate(BaseModel):
    branch_id: uuid.UUID
    type: CashTransactionType
    amount: Decimal
    memo: Optional[str] = None


class CashTransactionOut(BaseModel):
    id: uuid.UUID
    cashbox_id: Optional[uuid.UUID] = None
    type: CashTransactionType
    amount: Decimal
    balance_before: Decimal
    balance_after: Decimal
    memo: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class CashboxTransferCreate(BaseModel):
    from_branch_id: uuid.UUID
    to_branch_id: uuid.UUID
    amount: Decimal
    memo: Optional[str] = None

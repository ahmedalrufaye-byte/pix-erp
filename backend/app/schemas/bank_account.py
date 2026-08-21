import uuid
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class BankAccountCreate(BaseModel):
    name: str
    account_type: str = "BANK"
    bank_name: Optional[str] = None
    account_number: Optional[str] = None
    branch_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class BankAccountOut(BankAccountCreate):
    id: uuid.UUID
    is_active: bool
    account_id: Optional[uuid.UUID] = None
    balance: Decimal = Decimal("0")

    class Config:
        from_attributes = True


class BankAccountTransactionCreate(BaseModel):
    type: str  # RECEIPT أو PAYMENT
    amount: Decimal
    memo: Optional[str] = None

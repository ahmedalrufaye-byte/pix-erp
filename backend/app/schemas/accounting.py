import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.accounting import AccountType


class AccountCreate(BaseModel):
    code: str
    name: str
    type: AccountType
    parent_id: Optional[uuid.UUID] = None
    is_postable: bool = True


class AccountOut(AccountCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class AccountWithBalance(AccountOut):
    balance: Decimal = Decimal("0")


class JournalEntryLineOut(BaseModel):
    account_id: uuid.UUID
    account_code: str
    account_name: str
    cost_center_id: Optional[uuid.UUID] = None
    cost_center_name: Optional[str] = None
    debit: Decimal
    credit: Decimal

    class Config:
        from_attributes = True


class JournalEntryOut(BaseModel):
    id: uuid.UUID
    memo: Optional[str]
    date: datetime
    lines: list[JournalEntryLineOut]

    class Config:
        from_attributes = True


class ManualJournalLineIn(BaseModel):
    account_code: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    cost_center_id: Optional[uuid.UUID] = None


class ManualJournalEntryCreate(BaseModel):
    memo: str
    entry_date: Optional[datetime] = None
    lines: list[ManualJournalLineIn]


class AccountingPeriodOut(BaseModel):
    id: uuid.UUID
    period_label: str
    status: str
    closed_by_id: Optional[uuid.UUID] = None
    closed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PeriodActionRequest(BaseModel):
    period_label: str  # "YYYY-MM"

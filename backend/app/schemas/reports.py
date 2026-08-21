from decimal import Decimal
from datetime import datetime
import uuid
from pydantic import BaseModel


class TrialBalanceRow(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    opening_debit: Decimal = Decimal("0")
    opening_credit: Decimal = Decimal("0")
    period_debit: Decimal = Decimal("0")
    period_credit: Decimal = Decimal("0")
    debit: Decimal   # الرصيد الختامي مدين (نفس الاسم القديم، يبقى للتوافق مع PDF الموجود)
    credit: Decimal  # الرصيد الختامي دائن


class TrialBalanceOut(BaseModel):
    rows: list[TrialBalanceRow]
    total_debit: Decimal
    total_credit: Decimal
    is_balanced: bool


class AmountRow(BaseModel):
    code: str
    name: str
    amount: Decimal


class IncomeStatementOut(BaseModel):
    revenues: list[AmountRow]
    total_revenue: Decimal
    cogs: list[AmountRow]
    total_cogs: Decimal
    gross_profit: Decimal
    expenses: list[AmountRow]
    total_expenses: Decimal
    net_profit: Decimal


class BalanceSheetOut(BaseModel):
    assets: list[AmountRow]
    total_assets: Decimal
    liabilities: list[AmountRow]
    total_liabilities: Decimal
    equity: list[AmountRow]
    total_equity: Decimal
    is_balanced: bool


class GeneralLedgerRow(BaseModel):
    journal_entry_id: uuid.UUID
    date: datetime
    memo: str | None = None
    ref_type: str | None = None
    debit: Decimal
    credit: Decimal
    running_balance: Decimal


class GeneralLedgerOut(BaseModel):
    account_code: str
    account_name: str
    opening_balance: Decimal
    rows: list[GeneralLedgerRow]
    total_debit: Decimal
    total_credit: Decimal
    closing_balance: Decimal

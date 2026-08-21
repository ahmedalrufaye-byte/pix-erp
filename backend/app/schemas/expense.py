import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ExpenseCategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    account_code: str
    parent_id: Optional[uuid.UUID]

    class Config:
        from_attributes = True


class CostCenterCreate(BaseModel):
    name: str
    branch_id: Optional[uuid.UUID] = None


class CostCenterOut(CostCenterCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class ExpenseVendorCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    address: Optional[str] = None


class ExpenseVendorOut(ExpenseVendorCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class ExpenseCreate(BaseModel):
    branch_id: uuid.UUID
    category_id: uuid.UUID
    expense_vendor_id: Optional[uuid.UUID] = None
    cost_center_id: Optional[uuid.UUID] = None
    amount: Decimal
    description: Optional[str] = None
    receipt_number: Optional[str] = None
    document_type: str = "RECEIPT"
    payment_method: str = "CASH"
    status: str = "APPROVED"
    expense_date: Optional[datetime] = None


class ExpenseOut(BaseModel):
    id: uuid.UUID
    number: Optional[str]
    branch_id: uuid.UUID
    category_code: str
    category_id: Optional[uuid.UUID]
    expense_vendor_id: Optional[uuid.UUID]
    cost_center_id: Optional[uuid.UUID]
    amount: Decimal
    description: Optional[str]
    receipt_number: Optional[str]
    document_type: str
    payment_method: str
    status: str
    approved_by_id: Optional[uuid.UUID]
    approved_at: Optional[datetime]
    expense_date: datetime
    created_by_id: uuid.UUID

    class Config:
        from_attributes = True


class RecurringExpenseCreate(BaseModel):
    name: str
    branch_id: uuid.UUID
    category_id: uuid.UUID
    amount: Decimal
    frequency_label: str = "شهري"
    description: Optional[str] = None


class RecurringExpenseOut(RecurringExpenseCreate):
    id: uuid.UUID
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

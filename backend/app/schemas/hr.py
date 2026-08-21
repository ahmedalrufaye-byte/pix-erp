import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class EmployeeCreate(BaseModel):
    employee_number: str
    full_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    nationality: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    branch_id: uuid.UUID
    manager_id: Optional[uuid.UUID] = None
    hire_date: Optional[datetime] = None
    employment_type: str = "FULL_TIME"
    status: str = "ACTIVE"
    basic_salary: Decimal = Decimal("0")
    hourly_rate: Optional[Decimal] = None
    daily_rate: Optional[Decimal] = None
    payment_method: str = "CASH"
    bank_account_id: Optional[uuid.UUID] = None
    cost_center_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    nationality: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    manager_id: Optional[uuid.UUID] = None
    employment_type: Optional[str] = None
    status: Optional[str] = None
    hourly_rate: Optional[Decimal] = None
    daily_rate: Optional[Decimal] = None
    payment_method: Optional[str] = None
    bank_account_id: Optional[uuid.UUID] = None
    cost_center_id: Optional[uuid.UUID] = None


class EmployeeOut(BaseModel):
    id: uuid.UUID
    employee_number: str
    full_name: str
    phone: Optional[str]
    email: Optional[str]
    nationality: Optional[str]
    department: Optional[str]
    position: Optional[str]
    branch_id: uuid.UUID
    manager_id: Optional[uuid.UUID]
    hire_date: Optional[datetime]
    employment_type: str
    status: str
    basic_salary: Decimal
    hourly_rate: Optional[Decimal]
    daily_rate: Optional[Decimal]
    payment_method: str
    bank_account_id: Optional[uuid.UUID]
    cost_center_id: Optional[uuid.UUID]
    user_id: Optional[uuid.UUID]
    created_at: datetime

    class Config:
        from_attributes = True


class SalaryChangeCreate(BaseModel):
    new_salary: Decimal
    reason: Optional[str] = None


class SalaryHistoryOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    change_date: datetime
    previous_salary: Decimal
    new_salary: Decimal
    reason: Optional[str]
    created_by_id: uuid.UUID

    class Config:
        from_attributes = True


class LeaveTypeOut(BaseModel):
    id: uuid.UUID
    name: str
    annual_days_default: Decimal

    class Config:
        from_attributes = True


class LeaveRequestCreate(BaseModel):
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID
    start_date: datetime
    end_date: datetime
    days_count: Decimal
    reason: Optional[str] = None


class LeaveRequestOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID
    start_date: datetime
    end_date: datetime
    days_count: Decimal
    reason: Optional[str]
    status: str
    approved_by_id: Optional[uuid.UUID]
    created_at: datetime

    class Config:
        from_attributes = True


class LoanCreate(BaseModel):
    employee_id: uuid.UUID
    amount: Decimal
    installments_count: int


class LoanOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    amount: Decimal
    issue_date: datetime
    installments_count: int
    installment_amount: Decimal
    remaining_balance: Decimal
    status: str

    class Config:
        from_attributes = True


class BonusCreate(BaseModel):
    employee_id: uuid.UUID
    type: str = "FIXED"
    amount: Decimal
    reason: Optional[str] = None
    payroll_month: str


class BonusOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    type: str
    amount: Decimal
    reason: Optional[str]
    payroll_month: str
    approved_by_id: Optional[uuid.UUID]
    created_at: datetime

    class Config:
        from_attributes = True


class PenaltyCreate(BaseModel):
    employee_id: uuid.UUID
    type: str = "AMOUNT_DEDUCTION"
    reason: Optional[str] = None
    amount: Decimal = Decimal("0")
    payroll_month: str


class PenaltyOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    type: str
    reason: Optional[str]
    amount: Decimal
    payroll_month: str
    approved_by_id: Optional[uuid.UUID]
    created_at: datetime

    class Config:
        from_attributes = True


class AllowanceCreate(BaseModel):
    employee_id: uuid.UUID
    type: str = "OTHER"
    amount: Decimal


class AllowanceOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    type: str
    amount: Decimal
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class OvertimeCreate(BaseModel):
    employee_id: uuid.UUID
    hours: Decimal
    rate_per_hour: Decimal
    payroll_month: str


class OvertimeOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    date: datetime
    hours: Decimal
    rate_per_hour: Decimal
    payroll_month: str

    class Config:
        from_attributes = True


class AttendanceCreate(BaseModel):
    employee_id: uuid.UUID
    date: datetime
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: str = "PRESENT"
    late_minutes: int = 0


class AttendanceOut(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    date: datetime
    check_in: Optional[datetime]
    check_out: Optional[datetime]
    status: str
    late_minutes: int

    class Config:
        from_attributes = True


class PayrollRunCreate(BaseModel):
    month: str
    branch_id: Optional[uuid.UUID] = None


class PayrollLineOut(BaseModel):
    id: uuid.UUID
    payroll_run_id: uuid.UUID
    employee_id: uuid.UUID
    basic_salary: Decimal
    total_allowances: Decimal
    total_overtime: Decimal
    total_bonuses: Decimal
    total_deductions: Decimal
    net_salary: Decimal

    class Config:
        from_attributes = True


class PayrollRunOut(BaseModel):
    id: uuid.UUID
    month: str
    branch_id: Optional[uuid.UUID]
    status: str
    created_by_id: uuid.UUID
    created_at: datetime
    approved_by_id: Optional[uuid.UUID]
    approved_at: Optional[datetime]
    paid_at: Optional[datetime]
    lines: list[PayrollLineOut] = []

    class Config:
        from_attributes = True

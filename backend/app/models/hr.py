import uuid

from sqlalchemy import Column, String, Numeric, Integer, Boolean, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class Employee(Base):
    """ملف موظف - مستقل عن حساب الدخول (User) لكن يمكن ربطه بواحد اختياريًا عبر
    user_id لمن يحتاج دخولاً فعليًا للنظام (عامل يومي مثلاً غالبًا بلا حساب دخول)."""

    __tablename__ = "employees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_number = Column(String(30), unique=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=True)
    email = Column(String(150), nullable=True)
    nationality = Column(String(50), nullable=True)
    department = Column(String(100), nullable=True)
    position = Column(String(100), nullable=True)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    manager_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    hire_date = Column(DateTime(timezone=True), nullable=True)
    employment_type = Column(String(20), nullable=False, default="FULL_TIME")  # FULL_TIME/PART_TIME/CONTRACT/DAILY_WAGE
    status = Column(String(20), nullable=False, default="ACTIVE")  # ACTIVE/ON_LEAVE/SUSPENDED/RESIGNED/TERMINATED
    basic_salary = Column(Numeric(14, 2), nullable=False, default=0)
    hourly_rate = Column(Numeric(14, 2), nullable=True)
    daily_rate = Column(Numeric(14, 2), nullable=True)
    payment_method = Column(String(20), nullable=False, default="CASH")
    bank_account_id = Column(UUID(as_uuid=True), ForeignKey("bank_accounts.id"), nullable=True)
    cost_center_id = Column(UUID(as_uuid=True), ForeignKey("cost_centers.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SalaryHistory(Base):
    """سجل تاريخي للراتب - يُضاف سطر جديد عند كل تغيير، لا يُعدَّل القديم أبدًا."""

    __tablename__ = "salary_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    change_date = Column(DateTime(timezone=True), server_default=func.now())
    previous_salary = Column(Numeric(14, 2), nullable=False)
    new_salary = Column(Numeric(14, 2), nullable=False)
    reason = Column(String(255), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)


class LeaveType(Base):
    __tablename__ = "leave_types"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    annual_days_default = Column(Numeric(6, 2), nullable=False, default=0)


class LeaveRequest(Base):
    """طلب إجازة - status=PENDING لا يؤثر على شي، APPROVED فقط تُحتسب أيامه من الرصيد."""

    __tablename__ = "leave_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    leave_type_id = Column(UUID(as_uuid=True), ForeignKey("leave_types.id"), nullable=False)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    days_count = Column(Numeric(6, 2), nullable=False)
    reason = Column(String(500), nullable=True)
    status = Column(String(20), nullable=False, default="PENDING")  # PENDING/APPROVED/REJECTED
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class EmployeeLoan(Base):
    """سلفة/قرض موظف - القسط يُخصَم تلقائيًا من كل مسير راتب حتى ينتهي remaining_balance."""

    __tablename__ = "employee_loans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    issue_date = Column(DateTime(timezone=True), server_default=func.now())
    installments_count = Column(Integer, nullable=False)
    installment_amount = Column(Numeric(14, 2), nullable=False)
    remaining_balance = Column(Numeric(14, 2), nullable=False)
    status = Column(String(20), nullable=False, default="ACTIVE")  # ACTIVE/PAID_OFF
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)


class Bonus(Base):
    __tablename__ = "bonuses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    type = Column(String(20), nullable=False, default="FIXED")  # FIXED/PERFORMANCE/COMMISSION/SPECIAL
    amount = Column(Numeric(14, 2), nullable=False)
    reason = Column(String(255), nullable=True)
    payroll_month = Column(String(7), nullable=False)  # "YYYY-MM" - الشهر اللي تظهر فيه بالمسير
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Penalty(Base):
    __tablename__ = "penalties"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    type = Column(String(20), nullable=False, default="AMOUNT_DEDUCTION")  # WARNING/DAY_DEDUCTION/AMOUNT_DEDUCTION/SUSPENSION
    reason = Column(String(255), nullable=True)
    amount = Column(Numeric(14, 2), nullable=False, default=0)
    payroll_month = Column(String(7), nullable=False)
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Allowance(Base):
    """بدل ثابت شهري متكرر (سكن/نقل/طعام...) - يُضاف تلقائيًا لكل مسير راتب طالما is_active."""

    __tablename__ = "allowances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    type = Column(String(20), nullable=False, default="OTHER")  # POSITION/TRANSPORT/HOUSING/FOOD/HAZARD/PHONE/OTHER
    amount = Column(Numeric(14, 2), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class OvertimeRecord(Base):
    __tablename__ = "overtime_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    date = Column(DateTime(timezone=True), server_default=func.now())
    hours = Column(Numeric(6, 2), nullable=False)
    rate_per_hour = Column(Numeric(14, 2), nullable=False)
    payroll_month = Column(String(7), nullable=False)
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)


class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    date = Column(DateTime(timezone=True), nullable=False)
    check_in = Column(DateTime(timezone=True), nullable=True)
    check_out = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="PRESENT")  # PRESENT/ABSENT/LATE/EARLY_LEAVE
    late_minutes = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PayrollRun(Base):
    """مسير رواتب شهري - DRAFT (مسودة، بلا أثر محاسبي) → APPROVED (يرحّل قيدًا محاسبيًا
    فوريًا: مصروف رواتب مدين / رواتب مستحقة دائن) → PAID (يصرف فعليًا من الصندوق/البنك)."""

    __tablename__ = "payroll_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    month = Column(String(7), nullable=False)  # "YYYY-MM"
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)  # فارغ = كل الفروع
    status = Column(String(20), nullable=False, default="DRAFT")  # DRAFT/APPROVED/PAID
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)


class PayrollLine(Base):
    """سطر مسير راتب لموظف واحد - لقطة مُحسوبة وقت التوليد (Snapshot)، لا ترتبط حيًا
    براتب الموظف الحالي حتى لو تغيّر لاحقًا - يحافظ على دقة السجل التاريخي."""

    __tablename__ = "payroll_lines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payroll_run_id = Column(UUID(as_uuid=True), ForeignKey("payroll_runs.id"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    basic_salary = Column(Numeric(14, 2), nullable=False, default=0)
    total_allowances = Column(Numeric(14, 2), nullable=False, default=0)
    total_overtime = Column(Numeric(14, 2), nullable=False, default=0)
    total_bonuses = Column(Numeric(14, 2), nullable=False, default=0)
    total_deductions = Column(Numeric(14, 2), nullable=False, default=0)
    net_salary = Column(Numeric(14, 2), nullable=False, default=0)

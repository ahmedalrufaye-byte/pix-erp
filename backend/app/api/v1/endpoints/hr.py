from decimal import Decimal
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.hr import (
    Employee,
    SalaryHistory,
    LeaveType,
    LeaveRequest,
    EmployeeLoan,
    Bonus,
    Penalty,
    Allowance,
    OvertimeRecord,
    Attendance,
    PayrollRun,
    PayrollLine,
)
from app.models.role import RoleName
from app.models.cashbox import CashTransactionType
from app.schemas.hr import (
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeOut,
    SalaryChangeCreate,
    SalaryHistoryOut,
    LeaveTypeOut,
    LeaveRequestCreate,
    LeaveRequestOut,
    LoanCreate,
    LoanOut,
    BonusCreate,
    BonusOut,
    PenaltyCreate,
    PenaltyOut,
    AllowanceCreate,
    AllowanceOut,
    OvertimeCreate,
    OvertimeOut,
    AttendanceCreate,
    AttendanceOut,
    PayrollRunCreate,
    PayrollRunOut,
)
from app.api.deps import require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed
from app.models.user import User
from app.services.accounting_service import create_journal_entry
from app.services.cashbox_service import apply_cash_transaction
from app.services.audit_service import record_audit_event
from app.services import account_codes as AC
from app.services.pdf_report_service import build_payroll_pdf
from app.models.branch import Branch

router = APIRouter(prefix="/hr", tags=["الموظفون والرواتب"])

# مدير الفرع صار مسموحًا له - يدير موظفي فرعه فقط (نفس عزل المشتريات بالضبط)، عبر
# assert_employee_branch_allowed أدناه اللي تتحقق من فرع الموظف الفعلي بكل عملية
_HR_ROLES = (RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
SALARIES_PAYABLE = "21103"


def _get_employee_or_404(db: Session, employee_id) -> Employee:
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="الموظف غير موجود")
    return emp


def assert_employee_branch_allowed(db: Session, employee_id, current_user: User) -> Employee:
    """يتحقق أن الموظف المستهدَف يتبع فرعًا مسموحًا للمستخدم (نفس منطق assert_branch_allowed
    تمامًا، لكن منطلقًا من الموظف نفسه بدل branch_id مباشر بالطلب) - يرجّع الموظف لإعادة استخدامه."""
    emp = _get_employee_or_404(db, employee_id)
    assert_branch_allowed(emp.branch_id, current_user)
    return emp


def _next_employee_number(db: Session) -> str:
    last = db.query(Employee).order_by(Employee.employee_number.desc()).first()
    if not last or not last.employee_number.startswith("EMP-"):
        return "EMP-00001"
    try:
        n = int(last.employee_number.split("-")[1]) + 1
    except (IndexError, ValueError):
        n = db.query(Employee).count() + 1
    return f"EMP-{n:05d}"


# ---------------------------------------------------------------------------
# الموظفون
# ---------------------------------------------------------------------------


@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(
    branch_id: str | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    q: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(Employee)
    if effective_branch:
        query = query.filter(Employee.branch_id == effective_branch)
    if status_filter:
        query = query.filter(Employee.status == status_filter)
    if q:
        query = query.filter(Employee.full_name.ilike(f"%{q}%"))
    return query.order_by(Employee.full_name).all()


@router.get("/employees/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="الموظف غير موجود")
    assert_branch_allowed(emp.branch_id, current_user)
    return emp


@router.post("/employees", response_model=EmployeeOut, status_code=201)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_HR_ROLES)),
):
    assert_branch_allowed(payload.branch_id, current_user)
    data = payload.model_dump()
    if not data.get("employee_number"):
        data["employee_number"] = _next_employee_number(db)
    emp = Employee(**data)
    db.add(emp)
    db.flush()
    # أول سطر بسجل الراتب التاريخي - نقطة البداية
    db.add(SalaryHistory(employee_id=emp.id, previous_salary=0, new_salary=emp.basic_salary, reason="راتب التعيين", created_by_id=current_user.id))
    record_audit_event(db, actor_id=current_user.id, action="hr.employee.create", entity_type="employee", entity_id=emp.id, branch_id=payload.branch_id)
    db.commit()
    db.refresh(emp)
    return emp


@router.patch("/employees/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_HR_ROLES)),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="الموظف غير موجود")
    assert_branch_allowed(emp.branch_id, current_user)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(emp, key, value)
    db.commit()
    db.refresh(emp)
    return emp


@router.post("/employees/{employee_id}/salary-change", response_model=EmployeeOut)
def change_salary(
    employee_id: str,
    payload: SalaryChangeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_HR_ROLES)),
):
    """يزيد/يعدّل الراتب الأساسي - يحتفظ بالقديم بسجل salary_history، لا يُحذَف أو يُعدَّل أبدًا."""
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="الموظف غير موجود")
    assert_branch_allowed(emp.branch_id, current_user)
    db.add(SalaryHistory(employee_id=emp.id, previous_salary=emp.basic_salary, new_salary=payload.new_salary, reason=payload.reason, created_by_id=current_user.id))
    emp.basic_salary = payload.new_salary
    record_audit_event(db, actor_id=current_user.id, action="hr.salary.change", entity_type="employee", entity_id=emp.id, branch_id=emp.branch_id)
    db.commit()
    db.refresh(emp)
    return emp


@router.get("/employees/{employee_id}/salary-history", response_model=list[SalaryHistoryOut])
def get_salary_history(employee_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    assert_employee_branch_allowed(db, employee_id, current_user)
    return db.query(SalaryHistory).filter(SalaryHistory.employee_id == employee_id).order_by(SalaryHistory.change_date.desc()).all()


# ---------------------------------------------------------------------------
# الحضور والانصراف
# ---------------------------------------------------------------------------


@router.get("/attendance", response_model=list[AttendanceOut])
def list_attendance(employee_id: str | None = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Attendance)
    if employee_id:
        query = query.filter(Attendance.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    return query.order_by(Attendance.date.desc()).limit(200).all()


@router.post("/attendance", response_model=AttendanceOut, status_code=201)
def record_attendance(payload: AttendanceCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    record = Attendance(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


# ---------------------------------------------------------------------------
# الإجازات
# ---------------------------------------------------------------------------


@router.get("/leave-types", response_model=list[LeaveTypeOut])
def list_leave_types(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(LeaveType).order_by(LeaveType.name).all()


@router.get("/leave-requests", response_model=list[LeaveRequestOut])
def list_leave_requests(employee_id: str | None = Query(None), status_filter: str | None = Query(None, alias="status"), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(LeaveRequest)
    if employee_id:
        query = query.filter(LeaveRequest.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    if status_filter:
        query = query.filter(LeaveRequest.status == status_filter)
    return query.order_by(LeaveRequest.created_at.desc()).limit(200).all()


@router.post("/leave-requests", response_model=LeaveRequestOut, status_code=201)
def create_leave_request(payload: LeaveRequestCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    req = LeaveRequest(**payload.model_dump())
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@router.post("/leave-requests/{request_id}/approve", response_model=LeaveRequestOut)
def approve_leave_request(request_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    req = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    assert_employee_branch_allowed(db, req.employee_id, current_user)
    req.status = "APPROVED"
    req.approved_by_id = current_user.id
    record_audit_event(db, actor_id=current_user.id, action="hr.leave.approve", entity_type="leave_request", entity_id=req.id, branch_id=current_user.branch_id)
    db.commit()
    db.refresh(req)
    return req


@router.post("/leave-requests/{request_id}/reject", response_model=LeaveRequestOut)
def reject_leave_request(request_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    req = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")
    assert_employee_branch_allowed(db, req.employee_id, current_user)
    req.status = "REJECTED"
    req.approved_by_id = current_user.id
    record_audit_event(db, actor_id=current_user.id, action="hr.leave.reject", entity_type="leave_request", entity_id=req.id, branch_id=current_user.branch_id)
    db.commit()
    db.refresh(req)
    return req


@router.get("/leave-balance/{employee_id}")
def get_leave_balance(employee_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """الرصيد المستحق - المستخدم (المعتمد فقط) = المتبقي، لكل نوع إجازة."""
    assert_employee_branch_allowed(db, employee_id, current_user)
    leave_types = db.query(LeaveType).all()
    used_by_type = {}
    approved = db.query(LeaveRequest).filter(LeaveRequest.employee_id == employee_id, LeaveRequest.status == "APPROVED").all()
    for r in approved:
        used_by_type[r.leave_type_id] = used_by_type.get(r.leave_type_id, Decimal("0")) + r.days_count
    result = []
    for lt in leave_types:
        used = used_by_type.get(lt.id, Decimal("0"))
        result.append({"leave_type_id": lt.id, "leave_type_name": lt.name, "allocated": lt.annual_days_default, "used": used, "remaining": lt.annual_days_default - used})
    return result


# ---------------------------------------------------------------------------
# السلف والقروض
# ---------------------------------------------------------------------------


@router.get("/loans", response_model=list[LoanOut])
def list_loans(employee_id: str | None = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(EmployeeLoan)
    if employee_id:
        query = query.filter(EmployeeLoan.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    return query.order_by(EmployeeLoan.issue_date.desc()).all()


@router.post("/loans", response_model=LoanOut, status_code=201)
def create_loan(payload: LoanCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    if payload.installments_count <= 0:
        raise HTTPException(status_code=400, detail="عدد الأقساط يجب أن يكون أكبر من صفر")
    installment = (payload.amount / payload.installments_count).quantize(Decimal("1"))
    loan = EmployeeLoan(
        employee_id=payload.employee_id,
        amount=payload.amount,
        installments_count=payload.installments_count,
        installment_amount=installment,
        remaining_balance=payload.amount,
        created_by_id=current_user.id,
    )
    db.add(loan)
    record_audit_event(db, actor_id=current_user.id, action="hr.loan.create", entity_type="employee_loan", entity_id=loan.id, branch_id=current_user.branch_id)
    db.commit()
    db.refresh(loan)
    return loan


# ---------------------------------------------------------------------------
# المكافآت / العقوبات / البدلات / العمل الإضافي
# ---------------------------------------------------------------------------


@router.get("/bonuses", response_model=list[BonusOut])
def list_bonuses(employee_id: str | None = Query(None), payroll_month: str | None = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Bonus)
    if employee_id:
        query = query.filter(Bonus.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    if payroll_month:
        query = query.filter(Bonus.payroll_month == payroll_month)
    return query.order_by(Bonus.created_at.desc()).all()


@router.post("/bonuses", response_model=BonusOut, status_code=201)
def create_bonus(payload: BonusCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    bonus = Bonus(**payload.model_dump(), created_by_id=current_user.id, approved_by_id=current_user.id)
    db.add(bonus)
    record_audit_event(db, actor_id=current_user.id, action="hr.bonus.create", entity_type="bonus", entity_id=bonus.id, branch_id=current_user.branch_id)
    db.commit()
    db.refresh(bonus)
    return bonus


@router.get("/penalties", response_model=list[PenaltyOut])
def list_penalties(employee_id: str | None = Query(None), payroll_month: str | None = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Penalty)
    if employee_id:
        query = query.filter(Penalty.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    if payroll_month:
        query = query.filter(Penalty.payroll_month == payroll_month)
    return query.order_by(Penalty.created_at.desc()).all()


@router.post("/penalties", response_model=PenaltyOut, status_code=201)
def create_penalty(payload: PenaltyCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    penalty = Penalty(**payload.model_dump(), created_by_id=current_user.id, approved_by_id=current_user.id)
    db.add(penalty)
    record_audit_event(db, actor_id=current_user.id, action="hr.penalty.create", entity_type="penalty", entity_id=penalty.id, branch_id=current_user.branch_id)
    db.commit()
    db.refresh(penalty)
    return penalty


@router.get("/allowances", response_model=list[AllowanceOut])
def list_allowances(employee_id: str | None = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Allowance)
    if employee_id:
        query = query.filter(Allowance.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    return query.order_by(Allowance.created_at.desc()).all()


@router.post("/allowances", response_model=AllowanceOut, status_code=201)
def create_allowance(payload: AllowanceCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    allowance = Allowance(**payload.model_dump())
    db.add(allowance)
    db.commit()
    db.refresh(allowance)
    return allowance


@router.get("/overtime", response_model=list[OvertimeOut])
def list_overtime(employee_id: str | None = Query(None), payroll_month: str | None = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(OvertimeRecord)
    if employee_id:
        query = query.filter(OvertimeRecord.employee_id == employee_id)
    else:
        effective_branch = resolve_branch_scope(None, current_user)
        if effective_branch:
            query = query.join(Employee).filter(Employee.branch_id == effective_branch)
    if payroll_month:
        query = query.filter(OvertimeRecord.payroll_month == payroll_month)
    return query.order_by(OvertimeRecord.date.desc()).all()


@router.post("/overtime", response_model=OvertimeOut, status_code=201)
def create_overtime(payload: OvertimeCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    assert_employee_branch_allowed(db, payload.employee_id, current_user)
    record = OvertimeRecord(**payload.model_dump(), created_by_id=current_user.id, approved_by_id=current_user.id)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


# ---------------------------------------------------------------------------
# مسير الرواتب
# ---------------------------------------------------------------------------


@router.get("/payroll-runs", response_model=list[PayrollRunOut])
def list_payroll_runs(db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    query = db.query(PayrollRun)
    effective_branch = resolve_branch_scope(None, current_user)
    if effective_branch:
        query = query.filter(PayrollRun.branch_id == effective_branch)
    runs = query.order_by(PayrollRun.created_at.desc()).all()
    result = []
    for run in runs:
        lines = db.query(PayrollLine).filter(PayrollLine.payroll_run_id == run.id).all()
        result.append({**run.__dict__, "lines": lines})
    return result


@router.get("/payroll-runs/{run_id}", response_model=PayrollRunOut)
def get_payroll_run(run_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    run = db.query(PayrollRun).filter(PayrollRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="مسير الرواتب غير موجود")
    assert_branch_allowed(run.branch_id, current_user)
    lines = db.query(PayrollLine).filter(PayrollLine.payroll_run_id == run.id).all()
    return {**run.__dict__, "lines": lines}


@router.post("/payroll-runs", response_model=PayrollRunOut, status_code=201)
def generate_payroll_run(payload: PayrollRunCreate, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    """
    يولّد مسودة مسير رواتب لشهر محدَّد: لكل موظف نشط (ACTIVE) بنطاق الفرع، يحسب
    الأساسي + البدلات النشطة + العمل الإضافي المسجَّل لهذا الشهر + المكافآت لهذا
    الشهر - العقوبات لهذا الشهر - قسط أي سلفة نشطة = صافي الراتب. DRAFT بلا أي أثر
    محاسبي بعد - الترحيل الفعلي يصير فقط عند الاعتماد. مدير الفرع لازم يحدّد فرعه
    تحديدًا (ما يقدر يولّد مسيرًا لكل الفروع مجتمعة).
    """
    assert_branch_allowed(payload.branch_id, current_user)
    existing = db.query(PayrollRun).filter(PayrollRun.month == payload.month, PayrollRun.branch_id == payload.branch_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="يوجد مسير رواتب لنفس الشهر والفرع مسبقًا")

    query = db.query(Employee).filter(Employee.status == "ACTIVE")
    if payload.branch_id:
        query = query.filter(Employee.branch_id == payload.branch_id)
    employees = query.all()
    if not employees:
        raise HTTPException(status_code=400, detail="لا يوجد موظفون نشطون بهذا النطاق")

    run = PayrollRun(month=payload.month, branch_id=payload.branch_id, created_by_id=current_user.id)
    db.add(run)
    db.flush()

    for emp in employees:
        allowances_total = sum((a.amount for a in db.query(Allowance).filter(Allowance.employee_id == emp.id, Allowance.is_active.is_(True)).all()), Decimal("0"))
        overtime_total = sum((o.hours * o.rate_per_hour for o in db.query(OvertimeRecord).filter(OvertimeRecord.employee_id == emp.id, OvertimeRecord.payroll_month == payload.month).all()), Decimal("0"))
        bonuses_total = sum((b.amount for b in db.query(Bonus).filter(Bonus.employee_id == emp.id, Bonus.payroll_month == payload.month).all()), Decimal("0"))
        penalties_total = sum((p.amount for p in db.query(Penalty).filter(Penalty.employee_id == emp.id, Penalty.payroll_month == payload.month).all()), Decimal("0"))

        active_loans = db.query(EmployeeLoan).filter(EmployeeLoan.employee_id == emp.id, EmployeeLoan.status == "ACTIVE").all()
        loan_installments_total = Decimal("0")
        for loan in active_loans:
            due = min(loan.installment_amount, loan.remaining_balance)
            loan_installments_total += due

        total_deductions = penalties_total + loan_installments_total
        net_salary = emp.basic_salary + allowances_total + overtime_total + bonuses_total - total_deductions

        db.add(PayrollLine(
            payroll_run_id=run.id,
            employee_id=emp.id,
            basic_salary=emp.basic_salary,
            total_allowances=allowances_total,
            total_overtime=overtime_total,
            total_bonuses=bonuses_total,
            total_deductions=total_deductions,
            net_salary=net_salary,
        ))

    db.commit()
    db.refresh(run)
    lines = db.query(PayrollLine).filter(PayrollLine.payroll_run_id == run.id).all()
    return {**run.__dict__, "lines": lines}


@router.post("/payroll-runs/{run_id}/approve", response_model=PayrollRunOut)
def approve_payroll_run(run_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER))):
    """يعتمد المسير: يرحّل قيدًا محاسبيًا واحدًا (مصروف رواتب مدين / رواتب مستحقة الدفع دائن)
    بإجمالي صافي رواتب كل الأسطر، ويخصم أقساط السلف الفعلية من رصيدها المتبقي. مدير الفرع
    يقدر يعتمد مسير فرعه فقط - أي مسير آخر (فرع مختلف أو "كل الفروع") يُرفض له تلقائيًا."""
    run = db.query(PayrollRun).filter(PayrollRun.id == run_id).with_for_update().first()
    if not run:
        raise HTTPException(status_code=404, detail="مسير الرواتب غير موجود")
    assert_branch_allowed(run.branch_id, current_user)
    if run.status != "DRAFT":
        raise HTTPException(status_code=400, detail="المسير معتمد أصلاً أو مصروف")

    lines = db.query(PayrollLine).filter(PayrollLine.payroll_run_id == run.id).all()
    total_net = sum((l.net_salary for l in lines), Decimal("0"))
    if total_net <= 0:
        raise HTTPException(status_code=400, detail="إجمالي المسير صفر - لا يمكن الاعتماد")

    create_journal_entry(
        db,
        memo=f"مسير رواتب {run.month}",
        lines=[
            {"account_code": AC.EXPENSE_SALARIES, "debit": total_net, "credit": Decimal("0")},
            {"account_code": SALARIES_PAYABLE, "debit": Decimal("0"), "credit": total_net},
        ],
        ref_type="payroll_run",
        ref_id=run.id,
        branch_id=run.branch_id,
        created_by_id=current_user.id,
    )

    # نخصم فعليًا أقساط أي سلفة نشطة شارك بها هذا المسير، ونقفلها لو انتهت
    for line in lines:
        active_loans = db.query(EmployeeLoan).filter(EmployeeLoan.employee_id == line.employee_id, EmployeeLoan.status == "ACTIVE").all()
        for loan in active_loans:
            due = min(loan.installment_amount, loan.remaining_balance)
            if due <= 0:
                continue
            loan.remaining_balance -= due
            if loan.remaining_balance <= 0:
                loan.status = "PAID_OFF"

    run.status = "APPROVED"
    run.approved_by_id = current_user.id
    run.approved_at = datetime.utcnow()
    record_audit_event(db, actor_id=current_user.id, action="hr.payroll.approve", entity_type="payroll_run", entity_id=run.id, branch_id=run.branch_id)
    db.commit()
    db.refresh(run)
    return {**run.__dict__, "lines": lines}


@router.post("/payroll-runs/{run_id}/pay", response_model=PayrollRunOut)
def pay_payroll_run(run_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER))):
    """يصرف المسير فعليًا: رواتب مستحقة الدفع مدين / الصندوق دائن + ينقص رصيد الصندوق فعليًا."""
    run = db.query(PayrollRun).filter(PayrollRun.id == run_id).with_for_update().first()
    if not run:
        raise HTTPException(status_code=404, detail="مسير الرواتب غير موجود")
    assert_branch_allowed(run.branch_id, current_user)
    if run.status != "APPROVED":
        raise HTTPException(status_code=400, detail="يجب اعتماد المسير أولاً قبل الصرف")
    if not run.branch_id:
        raise HTTPException(status_code=400, detail="لا يمكن صرف مسير متعدد الفروع دفعة واحدة نقديًا - حدّد فرعًا عند إنشاء المسير")

    lines = db.query(PayrollLine).filter(PayrollLine.payroll_run_id == run.id).all()
    total_net = sum((l.net_salary for l in lines), Decimal("0"))

    apply_cash_transaction(
        db,
        branch_id=run.branch_id,
        type=CashTransactionType.PAYMENT,
        amount=total_net,
        memo=f"صرف مسير رواتب {run.month}",
        ref_type="payroll_run",
        ref_id=run.id,
        created_by_id=current_user.id,
    )
    create_journal_entry(
        db,
        memo=f"صرف مسير رواتب {run.month}",
        lines=[
            {"account_code": SALARIES_PAYABLE, "debit": total_net, "credit": Decimal("0")},
            {"account_code": AC.CASH, "debit": Decimal("0"), "credit": total_net},
        ],
        ref_type="payroll_run",
        ref_id=run.id,
        branch_id=run.branch_id,
        created_by_id=current_user.id,
    )
    run.status = "PAID"
    run.paid_at = datetime.utcnow()
    record_audit_event(db, actor_id=current_user.id, action="hr.payroll.pay", entity_type="payroll_run", entity_id=run.id, branch_id=run.branch_id)
    db.commit()
    db.refresh(run)
    return {**run.__dict__, "lines": lines}


@router.get("/payroll-runs/{run_id}/pdf")
def get_payroll_run_pdf(run_id: str, db: Session = Depends(get_db), current_user: User = Depends(require_roles(*_HR_ROLES))):
    """مسير الرواتب النهائي الشهري بكافة التفاصيل - PDF جاهز للطباعة والأرشفة."""
    run = db.query(PayrollRun).filter(PayrollRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="مسير الرواتب غير موجود")
    assert_branch_allowed(run.branch_id, current_user)
    lines = db.query(PayrollLine).filter(PayrollLine.payroll_run_id == run.id).all()
    employee_ids = [line.employee_id for line in lines]
    employees_map = {
        e.id: e.full_name
        for e in db.query(Employee).filter(Employee.id.in_(employee_ids)).all()
    } if employee_ids else {}

    branch_name = "كل الفروع"
    if run.branch_id:
        branch = db.query(Branch).filter(Branch.id == run.branch_id).first()
        branch_name = branch.name if branch else "—"

    pdf_data = {
        "lines": [
            {
                "employee_name": employees_map.get(line.employee_id, "—"),
                "basic_salary": line.basic_salary,
                "total_allowances": line.total_allowances,
                "total_overtime": line.total_overtime,
                "total_bonuses": line.total_bonuses,
                "total_deductions": line.total_deductions,
                "net_salary": line.net_salary,
            }
            for line in lines
        ]
    }
    pdf_bytes = build_payroll_pdf(pdf_data, "الشركة", branch_name, run.month)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="payroll-{run.month}.pdf"'},
    )

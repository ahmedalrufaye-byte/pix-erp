from decimal import Decimal
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc

from app.database import get_db
from app.models.expense import Expense, ExpenseCategory, CostCenter, RecurringExpense, ExpenseVendor
from app.models.role import RoleName
from app.models.cashbox import CashTransactionType
from app.models.branch import Branch
from app.schemas.expense import (
    ExpenseCreate,
    ExpenseOut,
    ExpenseCategoryOut,
    CostCenterCreate,
    CostCenterOut,
    RecurringExpenseCreate,
    RecurringExpenseOut,
    ExpenseVendorCreate,
    ExpenseVendorOut,
)
from app.api.deps import require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed
from app.models.user import User
from app.services.accounting_service import create_journal_entry
from app.services.cashbox_service import apply_cash_transaction
from app.services.audit_service import record_audit_event
from app.services.numbering_service import generate_with_retry, run_with_number_retry
from app.services.expense_pdf_service import build_expense_pdf, DOCUMENT_TYPE_LABELS
from app.services import account_codes as AC

router = APIRouter(prefix="/expenses", tags=["المصروفات"])

DOCUMENT_TYPES = {"PAYMENT_VOUCHER", "RECEIPT", "ACCOUNT_STATEMENT", "SPECIAL_APPROVAL", "OFFICIAL_LETTER"}


def _branch_code(db: Session, branch_id) -> str:
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="الفرع غير موجود")
    return branch.code


def _post_expense_accounting(db: Session, *, expense: Expense, current_user: User) -> None:
    """يرحّل مصروف معتمد فعليًا: ينقص الصندوق وينشئ القيد المحاسبي. يُستدعى عند الإنشاء
    المباشر (status=APPROVED) أو عند اعتماد مسودة لاحقًا - نفس المنطق بالضبط بالحالتين."""
    apply_cash_transaction(
        db,
        branch_id=expense.branch_id,
        type=CashTransactionType.PAYMENT,
        amount=expense.amount,
        memo=expense.description or "مصروف تشغيلي",
        ref_type="expense",
        ref_id=expense.id,
        created_by_id=current_user.id,
    )
    create_journal_entry(
        db,
        memo=expense.description or "مصروف تشغيلي",
        lines=[
            {"account_code": expense.category_code, "debit": expense.amount, "credit": Decimal("0"), "cost_center_id": expense.cost_center_id},
            {"account_code": AC.CASH, "debit": Decimal("0"), "credit": expense.amount},
        ],
        ref_type="expense",
        ref_id=expense.id,
        branch_id=expense.branch_id,
        created_by_id=current_user.id,
    )


# ---------------------------------------------------------------------------
# فئات المصروفات (رئيسية/فرعية) ومراكز التكلفة
# ---------------------------------------------------------------------------


@router.get("/categories", response_model=list[ExpenseCategoryOut])
def list_expense_categories(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """قائمة مسطّحة بكل الفئات (رئيسية وفرعية) - الفرونت يبنيها كشجرة عبر parent_id."""
    return db.query(ExpenseCategory).order_by(ExpenseCategory.name).all()


@router.get("/cost-centers", response_model=list[CostCenterOut])
def list_cost_centers(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(CostCenter).order_by(CostCenter.name).all()


@router.post("/cost-centers", response_model=CostCenterOut, status_code=201)
def create_cost_center(
    payload: CostCenterCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    cc = CostCenter(name=payload.name, branch_id=payload.branch_id)
    db.add(cc)
    db.commit()
    db.refresh(cc)
    return cc


# ---------------------------------------------------------------------------
# جهات المصروفات (Expense Vendors) - مستقلّة تمامًا عن موردي المشتريات (Supplier)
# ---------------------------------------------------------------------------


@router.get("/vendors", response_model=list[ExpenseVendorOut])
def list_expense_vendors(q: str | None = Query(None), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """قائمة جهات المصروفات - يدعم بحث كتابي عبر q (بحث كتابة واختيار، مو قائمة منسدلة عادية)."""
    query = db.query(ExpenseVendor)
    if q:
        query = query.filter(ExpenseVendor.name.ilike(f"%{q}%"))
    return query.order_by(ExpenseVendor.name).limit(100 if not q else 20).all()


@router.post("/vendors", response_model=ExpenseVendorOut, status_code=201)
def create_expense_vendor(
    payload: ExpenseVendorCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)),
):
    vendor = ExpenseVendor(name=payload.name, phone=payload.phone, address=payload.address)
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return vendor


# ---------------------------------------------------------------------------
# المصروفات
# ---------------------------------------------------------------------------


@router.post("", response_model=ExpenseOut, status_code=201)
def create_expense(
    payload: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    """
    تسجيل مصروف تشغيلي. status=APPROVED (الافتراضي) يرحّله محاسبيًا فورًا؛ status=DRAFT
    يسجّله فقط بانتظار اعتماد لاحق عبر /expenses/{id}/approve.
    """
    assert_branch_allowed(payload.branch_id, current_user)
    if payload.status not in {"DRAFT", "APPROVED"}:
        raise HTTPException(status_code=400, detail="الحالة يجب أن تكون DRAFT أو APPROVED")
    if payload.document_type not in DOCUMENT_TYPES:
        raise HTTPException(status_code=400, detail="نوع المستند غير معروف")
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="المبلغ يجب أن يكون أكبر من صفر")

    category = db.query(ExpenseCategory).filter(ExpenseCategory.id == payload.category_id).first()
    if not category:
        raise HTTPException(status_code=400, detail="فئة المصروف غير معروفة")

    # "مصروفات أخرى" (وكل فروعها) لازم توصف - عشان ما تصير حل سريع بدل تصنيف دقيق
    if category.account_code == AC.EXPENSE_OTHER and not (payload.description or "").strip():
        raise HTTPException(status_code=400, detail="مصروفات \"أخرى\" تتطلب وصفًا يوضّح طبيعة المصروف")

    def _create():
        number = generate_with_retry(db, model=Expense, prefix="EXP", branch_code=_branch_code(db, payload.branch_id))
        expense = Expense(
            number=number,
            branch_id=payload.branch_id,
            category_code=category.account_code,
            category_id=category.id,
            expense_vendor_id=payload.expense_vendor_id,
            cost_center_id=payload.cost_center_id,
            amount=payload.amount,
            description=payload.description,
            receipt_number=payload.receipt_number,
            document_type=payload.document_type,
            payment_method=payload.payment_method,
            status=payload.status,
            created_by_id=current_user.id,
        )
        if payload.expense_date:
            expense.expense_date = payload.expense_date
        if payload.status == "APPROVED":
            expense.approved_by_id = current_user.id
            expense.approved_at = datetime.utcnow()
        db.add(expense)
        db.flush()

        if payload.status == "APPROVED":
            _post_expense_accounting(db, expense=expense, current_user=current_user)

        record_audit_event(
            db, actor_id=current_user.id, action="expenses.create", entity_type="expense", entity_id=expense.id, branch_id=payload.branch_id
        )
        db.commit()
        db.refresh(expense)
        return expense

    return run_with_number_retry(db, _create)


@router.post("/{expense_id}/approve", response_model=ExpenseOut)
def approve_expense(
    expense_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    """يعتمد مصروفًا بحالة DRAFT: يرحّله محاسبيًا الآن (نفس منطق الإنشاء المباشر)."""
    expense = db.query(Expense).filter(Expense.id == expense_id).with_for_update().first()
    if not expense:
        raise HTTPException(status_code=404, detail="المصروف غير موجود")
    assert_branch_allowed(expense.branch_id, current_user)
    if expense.status == "APPROVED":
        raise HTTPException(status_code=400, detail="المصروف معتمد أصلاً")

    _post_expense_accounting(db, expense=expense, current_user=current_user)
    expense.status = "APPROVED"
    expense.approved_by_id = current_user.id
    expense.approved_at = datetime.utcnow()

    record_audit_event(
        db, actor_id=current_user.id, action="expenses.approve", entity_type="expense", entity_id=expense.id, branch_id=expense.branch_id
    )
    db.commit()
    db.refresh(expense)
    return expense


@router.get("/{expense_id}/pdf")
def get_expense_pdf(expense_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """يولّد PDF لسند صرف المصروف - يمكن معاينته أو طباعته مباشرة."""
    expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="المصروف غير موجود")
    assert_branch_allowed(expense.branch_id, current_user)

    branch = db.query(Branch).filter(Branch.id == expense.branch_id).first()
    category = db.query(ExpenseCategory).filter(ExpenseCategory.id == expense.category_id).first() if expense.category_id else None
    vendor = db.query(ExpenseVendor).filter(ExpenseVendor.id == expense.expense_vendor_id).first() if expense.expense_vendor_id else None
    cost_center = db.query(CostCenter).filter(CostCenter.id == expense.cost_center_id).first() if expense.cost_center_id else None
    created_by = db.query(User).filter(User.id == expense.created_by_id).first()
    approved_by = db.query(User).filter(User.id == expense.approved_by_id).first() if expense.approved_by_id else None

    pdf_bytes = build_expense_pdf(
        company_name="الشركة",
        branch_name=branch.name if branch else "—",
        expense_number=expense.number or "—",
        expense_date=expense.expense_date.strftime("%Y-%m-%d") if expense.expense_date else "—",
        status_label="معتمد" if expense.status == "APPROVED" else "مسودة",
        category_name=category.name if category else "—",
        description=expense.description or "",
        supplier_name=vendor.name if vendor else "",
        cost_center_name=cost_center.name if cost_center else "",
        payment_method_label="نقدي" if expense.payment_method == "CASH" else "حوالة بنكية",
        document_type=expense.document_type,
        receipt_number=expense.receipt_number or "",
        amount=expense.amount,
        created_by_name=created_by.full_name if created_by else "",
        approved_by_name=approved_by.full_name if approved_by else "",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{expense.number or expense.id}.pdf"'},
    )


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    branch_id: str | None = Query(None),
    category_id: str | None = Query(None),
    payment_method: str | None = Query(None),
    expense_vendor_id: str | None = Query(None),
    status: str | None = Query(None),
    receipt_number: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(Expense)
    if effective_branch:
        query = query.filter(Expense.branch_id == effective_branch)
    if category_id:
        query = query.filter(Expense.category_id == category_id)
    if payment_method:
        query = query.filter(Expense.payment_method == payment_method)
    if expense_vendor_id:
        query = query.filter(Expense.expense_vendor_id == expense_vendor_id)
    if status:
        query = query.filter(Expense.status == status)
    if receipt_number:
        query = query.filter(Expense.receipt_number.ilike(f"%{receipt_number}%"))
    if date_from:
        query = query.filter(Expense.expense_date >= date_from)
    if date_to:
        query = query.filter(Expense.expense_date <= date_to)
    return query.order_by(Expense.expense_date.desc()).limit(300).all()


@router.get("/summary")
def expenses_summary(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """بطاقات KPI لصفحة قائمة المصروفات: إجمالي هذا الشهر، الشهر السابق، أعلى فئة، عدد الحركات."""
    effective_branch = resolve_branch_scope(branch_id, current_user)

    def _base_query():
        q = db.query(Expense).filter(Expense.status == "APPROVED")
        if effective_branch:
            q = q.filter(Expense.branch_id == effective_branch)
        return q

    now = datetime.utcnow()
    this_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month_end = this_month_start - timedelta(seconds=1)
    last_month_start = last_month_end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    this_month_total = _base_query().filter(Expense.expense_date >= this_month_start).with_entities(sqlfunc.coalesce(sqlfunc.sum(Expense.amount), 0)).scalar()
    last_month_total = (
        _base_query()
        .filter(Expense.expense_date >= last_month_start, Expense.expense_date <= last_month_end)
        .with_entities(sqlfunc.coalesce(sqlfunc.sum(Expense.amount), 0))
        .scalar()
    )
    total_count = _base_query().count()

    top_category_row = (
        _base_query()
        .filter(Expense.expense_date >= this_month_start)
        .with_entities(Expense.category_id, sqlfunc.sum(Expense.amount).label("total"))
        .group_by(Expense.category_id)
        .order_by(sqlfunc.sum(Expense.amount).desc())
        .first()
    )
    top_category_name = None
    top_category_amount = 0
    if top_category_row and top_category_row.category_id:
        cat = db.query(ExpenseCategory).filter(ExpenseCategory.id == top_category_row.category_id).first()
        top_category_name = cat.name if cat else None
        top_category_amount = top_category_row.total

    return {
        "this_month_total": this_month_total,
        "last_month_total": last_month_total,
        "total_count": total_count,
        "top_category_name": top_category_name,
        "top_category_amount": top_category_amount,
    }


# ---------------------------------------------------------------------------
# مصروفات متكررة (قوالب - توليد يدوي، بدون جدولة تلقائية خلفية بعد)
# ---------------------------------------------------------------------------


@router.get("/recurring", response_model=list[RecurringExpenseOut])
def list_recurring_expenses(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(RecurringExpense).filter(RecurringExpense.is_active.is_(True)).order_by(RecurringExpense.name).all()


@router.post("/recurring", response_model=RecurringExpenseOut, status_code=201)
def create_recurring_expense(
    payload: RecurringExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    assert_branch_allowed(payload.branch_id, current_user)
    template = RecurringExpense(
        name=payload.name,
        branch_id=payload.branch_id,
        category_id=payload.category_id,
        amount=payload.amount,
        frequency_label=payload.frequency_label,
        description=payload.description,
        created_by_id=current_user.id,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@router.post("/recurring/{template_id}/generate", response_model=ExpenseOut, status_code=201)
def generate_expense_from_recurring(
    template_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    """ينشئ مصروفًا فعليًا معتمدًا مباشرة من قالب متكرر - يُستدعى يدويًا (زر \"إنشاء دفعة هذا الشهر\")."""
    template = db.query(RecurringExpense).filter(RecurringExpense.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="القالب غير موجود")
    assert_branch_allowed(template.branch_id, current_user)
    category = db.query(ExpenseCategory).filter(ExpenseCategory.id == template.category_id).first()
    if not category:
        raise HTTPException(status_code=400, detail="فئة القالب غير معروفة")

    expense = Expense(
        branch_id=template.branch_id,
        category_code=category.account_code,
        category_id=category.id,
        amount=template.amount,
        description=template.description or template.name,
        payment_method="CASH",
        status="APPROVED",
        created_by_id=current_user.id,
        approved_by_id=current_user.id,
        approved_at=datetime.utcnow(),
    )
    db.add(expense)
    db.flush()
    _post_expense_accounting(db, expense=expense, current_user=current_user)

    record_audit_event(
        db, actor_id=current_user.id, action="expenses.recurring.generate", entity_type="expense", entity_id=expense.id, branch_id=template.branch_id
    )
    db.commit()
    db.refresh(expense)
    return expense

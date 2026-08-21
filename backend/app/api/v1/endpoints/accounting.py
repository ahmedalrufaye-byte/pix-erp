from decimal import Decimal
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.accounting import Account, AccountType, JournalEntry, JournalEntryLine, AccountingPeriod
from app.models.role import RoleName
from app.schemas.accounting import AccountCreate, AccountWithBalance, JournalEntryOut, ManualJournalEntryCreate, AccountingPeriodOut, PeriodActionRequest
from app.api.deps import require_roles, get_current_user, resolve_branch_scope
from app.models.user import User
from app.services.accounting_service import create_journal_entry
from app.services import account_codes as AC
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/accounting", tags=["المحاسبة"])


def _account_balance(db: Session, account: Account, branch_id: str | None) -> Decimal:
    """
    يحسب رصيد الحساب من مجموع حركات القيود.
    إن مُرِّر branch_id يُحسب الرصيد لهذا الفرع فقط (عبر الانضمام مع JournalEntry)،
    وإلا يُحسب على مستوى الشركة كلها (كل الفروع مجتمعة) - وهذا افتراضي الإدارة المركزية.
    """
    query = db.query(JournalEntryLine).join(JournalEntry).filter(JournalEntryLine.account_id == account.id)
    if branch_id:
        query = query.filter(JournalEntry.branch_id == branch_id)

    total_debit = sum((l.debit for l in query), Decimal("0"))
    total_credit = sum((l.credit for l in query), Decimal("0"))
    if account.type in (AccountType.ASSET, AccountType.EXPENSE):
        return total_debit - total_credit
    return total_credit - total_debit


def _account_dict(a: Account) -> dict:
    return {"id": a.id, "code": a.code, "name": a.name, "type": a.type, "parent_id": a.parent_id, "is_postable": a.is_postable}


@router.get("/accounts", response_model=list[AccountWithBalance])
def list_accounts(
    branch_id: str | None = Query(None, description="فلترة الأرصدة بفرع معيّن - متاح للإدارة المركزية فقط"),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    """
    دليل حسابات موحّد للشركة كلها. الأرصدة تُحسب:
    - مجمّعة لكل الفروع افتراضيًا (للإدارة المركزية)، أو مفلترة بفرع واحد لو طُلب صراحة.
    - مقيّدة إجباريًا بفرع مدير الفرع نفسه (لا يرى أرصدة فروع أخرى).
    """
    effective_branch = resolve_branch_scope(branch_id, current_user)
    accounts = db.query(Account).order_by(Account.code).all()
    return [
        AccountWithBalance(**_account_dict(a), balance=_account_balance(db, a, effective_branch))
        for a in accounts
    ]


@router.post("/accounts", response_model=AccountWithBalance, status_code=201)
def create_account(
    payload: AccountCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.ACCOUNTANT)),
):
    if db.query(Account).filter(Account.code == payload.code).first():
        raise HTTPException(status_code=409, detail="رمز الحساب مستخدم بالفعل")
    account = Account(**payload.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return AccountWithBalance(**_account_dict(account), balance=Decimal("0"))


def _entry_to_out(e: JournalEntry) -> JournalEntryOut:
    lines = [
        {
            "account_id": l.account_id,
            "account_code": l.account.code,
            "account_name": l.account.name,
            "cost_center_id": l.cost_center_id,
            "cost_center_name": l.cost_center.name if l.cost_center else None,
            "debit": l.debit,
            "credit": l.credit,
        }
        for l in e.lines
    ]
    return JournalEntryOut(id=e.id, memo=e.memo, date=e.date, lines=lines)


@router.get("/journal-entries", response_model=list[JournalEntryOut])
def list_journal_entries(
    branch_id: str | None = Query(None, description="فلترة بفرع معيّن - متاح للإدارة المركزية فقط"),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(JournalEntry)
    if effective_branch:
        query = query.filter(JournalEntry.branch_id == effective_branch)
    entries = query.order_by(JournalEntry.date.desc()).limit(50).all()
    return [_entry_to_out(e) for e in entries]


@router.get("/journal-entries/{entry_id}", response_model=JournalEntryOut)
def get_journal_entry(
    entry_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    """قيد واحد بكل تفاصيله - يُستخدم من دفتر الأستاذ لفتح القيد الأصلي مهما كان قديمًا (بعكس القائمة المحدودة بآخر 50)"""
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="القيد غير موجود")
    return _entry_to_out(entry)


@router.post("/journal-entries", response_model=JournalEntryOut, status_code=201)
def create_manual_journal_entry(
    payload: ManualJournalEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.ACCOUNTANT)),
):
    entry = create_journal_entry(
        db,
        memo=payload.memo,
        lines=[l.model_dump() for l in payload.lines],
        ref_type="manual",
        branch_id=current_user.branch_id,
        created_by_id=current_user.id,
        entry_date=payload.entry_date,
    )
    db.commit()
    db.refresh(entry)
    return _entry_to_out(entry)


@router.get("/branch-comparison")
def branch_comparison(
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    """
    مقارنة سريعة بين الفروع: إجمالي المبيعات وصافي رصيد الصندوق لكل فرع.
    متاحة للإدارة المركزية فقط - أساس شاشة "مقارنة الفروع" المطلوبة.
    """
    from app.models.branch import Branch

    sales_account = db.query(Account).filter(Account.code == AC.SALES_REVENUE).first()
    cash_account = db.query(Account).filter(Account.code == AC.CASH).first()

    branches = db.query(Branch).filter(Branch.is_active.is_(True)).all()
    result = []
    for b in branches:
        sales = _account_balance(db, sales_account, str(b.id)) if sales_account else Decimal("0")
        cash = _account_balance(db, cash_account, str(b.id)) if cash_account else Decimal("0")
        result.append({"branch_id": b.id, "branch_name": b.name, "sales": sales, "cash_balance": cash})
    return result


# ---------------------------------------------------------------------------
# الفترات المحاسبية - إغلاق فترة يمنع أي قيد يدوي جديد بتاريخ ضمنها
# ---------------------------------------------------------------------------


@router.get("/periods", response_model=list[AccountingPeriodOut])
def list_accounting_periods(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    """كل الفترات اللي أُغلقت أو أُعيد فتحها صراحة - أي شهر غير موجود هنا يُعتبَر مفتوحًا افتراضيًا"""
    return db.query(AccountingPeriod).order_by(AccountingPeriod.period_label.desc()).all()


@router.post("/periods/close", response_model=AccountingPeriodOut)
def close_accounting_period(
    payload: PeriodActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    """يغلق فترة (شهر) - بعدها أي قيد يدوي جديد بتاريخ ضمن هذا الشهر يُرفَض تلقائيًا"""
    period = db.query(AccountingPeriod).filter(AccountingPeriod.period_label == payload.period_label).first()
    if not period:
        period = AccountingPeriod(period_label=payload.period_label)
        db.add(period)
    if period.status == "CLOSED":
        raise HTTPException(status_code=400, detail="الفترة مُغلَقة أصلاً")
    period.status = "CLOSED"
    period.closed_by_id = current_user.id
    period.closed_at = datetime.utcnow()
    record_audit_event(db, actor_id=current_user.id, action="accounting.period.close", entity_type="accounting_period", entity_id=period.id, branch_id=None)
    db.commit()
    db.refresh(period)
    return period


@router.post("/periods/reopen", response_model=AccountingPeriodOut)
def reopen_accounting_period(
    payload: PeriodActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN)),
):
    """يعيد فتح فترة مُغلَقة - صلاحية عليا فقط (SUPER_ADMIN حصرًا) لأنها تتيح تعديل الماضي المُقفَل"""
    period = db.query(AccountingPeriod).filter(AccountingPeriod.period_label == payload.period_label).first()
    if not period or period.status != "CLOSED":
        raise HTTPException(status_code=400, detail="الفترة غير مُغلَقة أصلاً")
    period.status = "OPEN"
    period.closed_by_id = None
    period.closed_at = None
    record_audit_event(db, actor_id=current_user.id, action="accounting.period.reopen", entity_type="accounting_period", entity_id=period.id, branch_id=None)
    db.commit()
    db.refresh(period)
    return period

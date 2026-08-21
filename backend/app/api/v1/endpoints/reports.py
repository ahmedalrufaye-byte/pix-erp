from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.role import RoleName
from app.models.branch import Branch
from app.schemas.reports import TrialBalanceOut, IncomeStatementOut, BalanceSheetOut, GeneralLedgerOut
from app.api.deps import require_roles, resolve_branch_scope
from app.models.user import User
from app.services import reports_service
from app.services.pdf_report_service import (
    build_trial_balance_pdf,
    build_income_statement_pdf,
    build_balance_sheet_pdf,
)

router = APIRouter(prefix="/reports", tags=["التقارير"])

COMPANY_NAME = "نظام إدارة الشركة"

# التقارير المالية القياسية متاحة فقط للإدارة المركزية (Super Admin / General Manager / Accountant)
# - وهذا يطابق طلب "المقر الرئيسي يراقب المبيعات والحسابات والتقارير"
_ALLOWED_ROLES = (RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)


def _branch_label(db: Session, branch_id: str | None) -> str:
    if not branch_id:
        return "كل الفروع (موحّد)"
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    return branch.name if branch else "غير معروف"


@router.get("/trial-balance", response_model=TrialBalanceOut)
def get_trial_balance(
    branch_id: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    """ميزان المراجعة: كل الحسابات النشطة بأرصدتها (افتتاحي/حركة الفترة/ختامي)، مع التحقق من توازن مدين/دائن"""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    return reports_service.trial_balance(db, effective_branch, date_from, date_to)


@router.get("/trial-balance/pdf")
def get_trial_balance_pdf(
    branch_id: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    data = reports_service.trial_balance(db, effective_branch, date_from, date_to)
    pdf_bytes = build_trial_balance_pdf(data, COMPANY_NAME, _branch_label(db, effective_branch))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": "inline; filename=trial-balance.pdf"
    })


@router.get("/income-statement", response_model=IncomeStatementOut)
def get_income_statement(
    branch_id: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    """قائمة الدخل لفترة محدَّدة: الإيرادات - تكلفة البضاعة المباعة = مجمل الربح، ثم - المصروفات = صافي الربح"""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    return reports_service.income_statement(db, effective_branch, date_from, date_to)


@router.get("/income-statement/pdf")
def get_income_statement_pdf(
    branch_id: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    data = reports_service.income_statement(db, effective_branch, date_from, date_to)
    pdf_bytes = build_income_statement_pdf(data, COMPANY_NAME, _branch_label(db, effective_branch))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": "inline; filename=income-statement.pdf"
    })


@router.get("/balance-sheet", response_model=BalanceSheetOut)
def get_balance_sheet(
    branch_id: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    """الميزانية العمومية كما بتاريخ محدَّد (date_to): الأصول = الخصوم + حقوق الملكية (بما فيها أرباح الفترة غير الموزّعة)"""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    return reports_service.balance_sheet(db, effective_branch, date_to)


@router.get("/balance-sheet/pdf")
def get_balance_sheet_pdf(
    branch_id: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    data = reports_service.balance_sheet(db, effective_branch, date_to)
    pdf_bytes = build_balance_sheet_pdf(data, COMPANY_NAME, _branch_label(db, effective_branch))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": "inline; filename=balance-sheet.pdf"
    })


@router.get("/general-ledger/{account_id}", response_model=GeneralLedgerOut)
def get_general_ledger(
    account_id: str,
    branch_id: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    """دفتر الأستاذ لحساب واحد: رصيد سابق + كل الحركات بترتيب زمني برصيد جارٍ - اضغط أي حساب بميزان المراجعة للوصول له"""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    result = reports_service.general_ledger(db, account_id, effective_branch, date_from, date_to)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="الحساب غير موجود")
    return result


@router.get("/ar-aging")
def get_ar_aging(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    """تقرير أعمار ديون العملاء - دقيق 100% (مبني على paid_amount الفعلي لكل فاتورة)"""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    return reports_service.ar_aging(db, effective_branch)


@router.get("/ap-aging")
def get_ap_aging(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*_ALLOWED_ROLES)),
):
    """تقرير أعمار ذمم الموردين - تقريبي (أوامر الشراء لا تحمل paid_amount فردي، التفاصيل توضيحية فقط، الإجمالي مطابق للرصيد الفعلي)"""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    return reports_service.ap_aging(db, effective_branch)

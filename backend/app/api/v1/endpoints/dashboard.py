from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.branch import Branch
from app.models.product import Product
from app.models.user import User as UserModel
from app.models.sales import Invoice
from app.models.cashbox import Cashbox
from app.api.deps import get_current_user, resolve_branch_scope

router = APIRouter(prefix="/dashboard", tags=["لوحة التحكم"])


@router.get("/summary")
def dashboard_summary(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """مؤشرات فعلية: عدد الفروع/المنتجات/المستخدمين + مبيعات اليوم + رصيد الصندوق + قيمة المخزون التقريبية."""
    from datetime import datetime, timezone

    effective_branch = resolve_branch_scope(branch_id, current_user)

    today = datetime.now(timezone.utc).date()
    sales_query = db.query(Invoice).filter(Invoice.issue_date >= today)
    if effective_branch:
        sales_query = sales_query.filter(Invoice.branch_id == effective_branch)
    today_sales = sum((inv.total for inv in sales_query.all()), Decimal("0"))

    cashbox_query = db.query(Cashbox)
    if effective_branch:
        cashbox_query = cashbox_query.filter(Cashbox.branch_id == effective_branch)
    total_cash = sum((c.balance for c in cashbox_query.all()), Decimal("0"))

    return {
        "branches_count": db.query(Branch).filter(Branch.is_active.is_(True)).count(),
        "products_count": db.query(Product).filter(Product.is_active.is_(True)).count(),
        "users_count": db.query(UserModel).filter(UserModel.is_active.is_(True)).count(),
        "today_sales": today_sales,
        "cash_balance": total_cash,
        "currency": "IQD",
    }


@router.get("/kpi/today-sales")
def kpi_today_sales(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """مؤشر مبيعات اليوم فقط - مسار خفيف تستخدمه واجهة الدقة لتحديث بطاقة KPI بشكل متكرر."""
    from datetime import datetime, timezone

    effective_branch = resolve_branch_scope(branch_id, current_user)
    today = datetime.now(timezone.utc).date()
    query = db.query(Invoice).filter(Invoice.issue_date >= today)
    if effective_branch:
        query = query.filter(Invoice.branch_id == effective_branch)
    invoices = query.all()
    return {
        "date": str(today),
        "invoices_count": len(invoices),
        "total_sales": sum((inv.total for inv in invoices), Decimal("0")),
        "currency": "IQD",
    }

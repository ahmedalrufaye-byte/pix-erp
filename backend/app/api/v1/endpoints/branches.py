from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.branch import Branch, Warehouse
from app.models.role import RoleName
from app.schemas.branch import BranchCreate, BranchOut, WarehouseCreate, WarehouseOut
from app.api.deps import require_roles, get_current_user
from app.models.user import User
from app.models.cashbox import Cashbox
from decimal import Decimal

router = APIRouter(prefix="/branches", tags=["الفروع والمخازن"])


@router.get("", response_model=list[BranchOut])
def list_branches(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    مدير الفرع وموظفوه يرون فرعهم فقط. الإدارة المركزية (سوبر أدمن/مدير عام/محاسب) ترى كل الفروع.
    """
    if current_user.role.name in {RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT}:
        return db.query(Branch).all()
    if current_user.branch_id:
        return db.query(Branch).filter(Branch.id == current_user.branch_id).all()
    return []


@router.post("", response_model=BranchOut, status_code=201)
def create_branch(
    payload: BranchCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER)),
):
    if db.query(Branch).filter(Branch.code == payload.code).first():
        raise HTTPException(status_code=409, detail="رمز الفرع مستخدم بالفعل")

    branch = Branch(**payload.model_dump())
    db.add(branch)
    db.flush()  # للحصول على branch.id قبل الـ commit

    # كل فرع جديد يحصل تلقائيًا على مخزن افتراضي بنفس اسمه
    default_warehouse = Warehouse(branch_id=branch.id, name=f"مخزن {branch.name}", is_default=True)
    db.add(default_warehouse)

    # كل فرع جديد يحصل تلقائيًا على صندوق نقدي خاص به
    db.add(Cashbox(branch_id=branch.id, balance=Decimal("0")))

    db.commit()
    db.refresh(branch)
    return branch


@router.get("/{branch_id}/warehouses", response_model=list[WarehouseOut])
def list_branch_warehouses(
    branch_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    كان هذا المسار بدون أي مصادقة (ثغرة أمنية مُصلَحة). الآن: يتطلب توكن صالح،
    وبقية الأدوار (غير الإدارة المركزية) لا يمكنها الاطلاع إلا على مخازن فرعها.
    """
    if current_user.role.name not in {RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT}:
        if not current_user.branch_id or str(current_user.branch_id) != str(branch_id):
            raise HTTPException(status_code=403, detail="لا يمكنك الاطلاع على مخازن فرع آخر")
    return db.query(Warehouse).filter(Warehouse.branch_id == branch_id).all()


@router.post("/warehouses", response_model=WarehouseOut, status_code=201)
def create_warehouse(
    payload: WarehouseCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER)),
):
    warehouse = Warehouse(**payload.model_dump())
    db.add(warehouse)
    db.commit()
    db.refresh(warehouse)
    return warehouse

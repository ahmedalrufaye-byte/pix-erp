from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database import get_db
from app.models.user import User
from app.models.role import RoleName

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="نوع التوكن غير صالح")
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="الجلسة غير صالحة أو منتهية")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="المستخدم غير موجود أو معطّل")
    return user


def require_roles(*allowed_roles: RoleName):
    """
    Dependency factory: يقيّد الوصول لمسار معيّن على أدوار محددة.
    مثال: Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER))
    """

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="لا تملك صلاحية الوصول لهذا الإجراء",
            )
        return current_user

    return checker


def require_permission(*permission_codes: str):
    """
    Dependency factory دقيقة على مستوى الصلاحية الفردية (وليس الدور كاملاً)، مثل:
    Depends(require_permission("sales.create")). يكفي أن يملك المستخدم دورًا يحمل
    واحدة على الأقل من الصلاحيات المذكورة. Super Admin يتجاوز الفحص دائمًا.
    """

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name == RoleName.SUPER_ADMIN:
            return current_user
        role_permission_codes = {p.code for p in current_user.role.permissions}
        if not role_permission_codes.intersection(permission_codes):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="لا تملك الصلاحية المطلوبة لهذا الإجراء",
            )
        return current_user

    return checker


def can_view_cost_price(current_user: User = Depends(get_current_user)) -> bool:
    """يحدد إن كان بإمكان المستخدم الحالي رؤية سعر التكلفة وهامش الربح - محصور بموظف
    المبيعات وموظف المخزن فقط حسب مواصفات الأدوار الأصلية؛ مدير الفرع يحتاج رؤية
    تكلفة/هامش فرعه لاتخاذ قرارات العمل، فهو مسموح له."""
    return current_user.role.name in {
        RoleName.SUPER_ADMIN,
        RoleName.GENERAL_MANAGER,
        RoleName.ACCOUNTANT,
        RoleName.BRANCH_MANAGER,
    }


CENTRAL_ROLES = {RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT}


def resolve_branch_scope(requested_branch_id: str | None, current_user: User) -> str | None:
    """
    يحدد الفرع الفعلي المسموح للمستخدم رؤية بياناته (للقراءة/التقارير):
    - الإدارة المركزية (Super Admin / General Manager / Accountant): تشوف كل الفروع افتراضيًا
      (None = بدون فلترة)، أو فرع محدد لو طلبته صراحة (لمقارنة/تركيز على فرع واحد).
    - بقية الأدوار (مدير فرع، مبيعات، مخزن): تُقيَّد إجباريًا بفرعها، وأي branch_id آخر يُتجاهل.
    """
    if current_user.role.name in CENTRAL_ROLES:
        return requested_branch_id
    return str(current_user.branch_id) if current_user.branch_id else None


def assert_branch_allowed(branch_id, current_user: User) -> None:
    """
    يتحقق أن المستخدم مسموح له بالكتابة على هذا الفرع تحديدًا (للعمليات التي تُنشئ/تُعدّل بيانات،
    وليس فقط القراءة). الإدارة المركزية تُسمح لها بأي فرع. بقية الأدوار تُقيَّد بفرعها الحصري -
    أي محاولة إرسال branch_id مختلف عن فرع المستخدم تُرفض فورًا (403)، بدل تجاهلها بصمت كما في
    resolve_branch_scope (المناسبة فقط للقراءة/الفلترة).
    """
    if current_user.role.name in CENTRAL_ROLES:
        return
    if not current_user.branch_id or str(current_user.branch_id) != str(branch_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="لا يمكنك تنفيذ هذا الإجراء على فرع غير فرعك",
        )


def assert_warehouse_allowed(db: Session, warehouse_id, current_user: User) -> None:
    """نفس assert_branch_allowed لكن انطلاقًا من warehouse_id (يُترجم لفرعه أولاً)."""
    from app.models.branch import Warehouse

    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(status_code=404, detail="المخزن غير موجود")
    assert_branch_allowed(warehouse.branch_id, current_user)

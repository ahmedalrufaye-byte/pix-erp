from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.role import Role
from app.schemas.role import RoleOut
from app.api.deps import get_current_user

router = APIRouter(prefix="/roles", tags=["الأدوار والصلاحيات"])


@router.get("", response_model=list[RoleOut])
def list_roles(db: Session = Depends(get_db), _=Depends(get_current_user)):
    """
    قائمة الأدوار الستة مع الصلاحيات الدقيقة المرتبطة بكل دور - للقراءة فقط.
    تُستخدم بواجهة "إضافة مستخدم" لعرض ما يشمله كل دور قبل اختياره (RBAC مبني على الدور،
    لا يوجد تخصيص صلاحيات فردي لكل مستخدم في هذا الإصدار).
    """
    roles = db.query(Role).all()
    return [
        RoleOut(
            name=role.name.value,
            label_ar=role.label_ar,
            permissions=[{"code": p.code, "description": p.description} for p in role.permissions],
        )
        for role in roles
    ]

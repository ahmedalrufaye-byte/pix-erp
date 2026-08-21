from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.role import Role, RoleName
from app.schemas.auth import UserCreate, UserOut, UserUpdate, ChangePasswordRequest, AdminResetPasswordRequest
from app.core.security import hash_password, verify_password
from app.api.deps import require_roles, get_current_user
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/users", tags=["المستخدمون"])


def _to_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        role_name=user.role.name.value,
        branch_id=user.branch_id,
        is_active=user.is_active,
    )


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _to_user_out(current_user)


@router.get("", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER)),
):
    users = db.query(User).all()
    return [_to_user_out(u) for u in users]


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER)),
):
    if payload.email and db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="البريد الإلكتروني مستخدم بالفعل")
    if payload.phone and db.query(User).filter(User.phone == payload.phone).first():
        raise HTTPException(status_code=409, detail="رقم الهاتف مستخدم بالفعل")

    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="الدور المحدد غير موجود")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        branch_id=payload.branch_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _to_user_out(user)


# ---------------------------------------------------------------------------
# تحديث بيانات المستخدم (الاسم/البريد/الهاتف/الدور/الفرع/التفعيل)
# ---------------------------------------------------------------------------


@router.patch("/me", response_model=UserOut)
def update_my_profile(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    يسمح لأي مستخدم بتعديل بياناته الأساسية (الاسم/البريد/الهاتف) بنفسه - بدون الدور أو
    الفرع أو التفعيل (هذه محصورة بالأدمن عبر /users/{user_id} أدناه).
    """
    if payload.role_name is not None or payload.branch_id is not None or payload.is_active is not None:
        raise HTTPException(status_code=403, detail="لا يمكنك تعديل دورك أو فرعك أو حالة تفعيلك بنفسك - راجع الإدارة")

    _apply_profile_update(db, user=current_user, payload=payload, actor_id=current_user.id)
    db.commit()
    db.refresh(current_user)
    return _to_user_out(current_user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER)),
):
    """تحديث كامل لبيانات أي مستخدم (بما فيها الدور/الفرع/التفعيل) - للإدارة المركزية فقط."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")

    if payload.role_name is not None:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if not role:
            raise HTTPException(status_code=400, detail="الدور المحدد غير موجود")
        user.role_id = role.id

    if payload.branch_id is not None:
        user.branch_id = payload.branch_id

    if payload.is_active is not None:
        user.is_active = payload.is_active

    _apply_profile_update(db, user=user, payload=payload, actor_id=current_user.id)
    db.commit()
    db.refresh(user)
    return _to_user_out(user)


def _apply_profile_update(db: Session, *, user: User, payload: UserUpdate, actor_id) -> None:
    changes = {}
    if payload.full_name is not None and payload.full_name != user.full_name:
        changes["full_name"] = {"before": user.full_name, "after": payload.full_name}
        user.full_name = payload.full_name

    if payload.email is not None and payload.email != user.email:
        existing = db.query(User).filter(User.email == payload.email, User.id != user.id).first()
        if existing:
            raise HTTPException(status_code=409, detail="البريد الإلكتروني مستخدم بالفعل من مستخدم آخر")
        changes["email"] = {"before": user.email, "after": payload.email}
        user.email = payload.email

    if payload.phone is not None and payload.phone != user.phone:
        existing = db.query(User).filter(User.phone == payload.phone, User.id != user.id).first()
        if existing:
            raise HTTPException(status_code=409, detail="رقم الهاتف مستخدم بالفعل من مستخدم آخر")
        changes["phone"] = {"before": user.phone, "after": payload.phone}
        user.phone = payload.phone

    if changes:
        record_audit_event(
            db,
            actor_id=actor_id,
            action="user.update",
            entity_type="user",
            entity_id=user.id,
            branch_id=user.branch_id,
            changes=changes,
        )


# ---------------------------------------------------------------------------
# كلمة المرور
# ---------------------------------------------------------------------------


@router.post("/me/change-password", status_code=200)
def change_my_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """يغيّر المستخدم كلمة مروره بنفسه - يتطلب معرفة كلمة المرور الحالية للتأكيد."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=401, detail="كلمة المرور الحالية غير صحيحة")

    current_user.password_hash = hash_password(payload.new_password)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="user.change_password",
        entity_type="user",
        entity_id=current_user.id,
        branch_id=current_user.branch_id,
    )
    db.commit()
    return {"detail": "تم تغيير كلمة المرور بنجاح"}


@router.post("/{user_id}/reset-password", status_code=200)
def admin_reset_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER)),
):
    """يعيد الأدمن/المدير تعيين كلمة مرور مستخدم آخر بدون معرفة القديمة (مستخدم نسي كلمة مروره)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")

    user.password_hash = hash_password(payload.new_password)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="user.admin_reset_password",
        entity_type="user",
        entity_id=user.id,
        branch_id=user.branch_id,
    )
    db.commit()
    return {"detail": f"تم إعادة تعيين كلمة مرور {user.full_name} بنجاح"}

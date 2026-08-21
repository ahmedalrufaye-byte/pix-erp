from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session
from jose import JWTError

from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, RefreshRequest
from app.core.security import verify_password, create_access_token, create_refresh_token, decode_token
from app.core.rate_limit import enforce_rate_limit, clear_rate_limit
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/auth", tags=["المصادقة"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """
    تسجيل الدخول بواسطة البريد الإلكتروني أو رقم الهاتف.
    محمي بتحديد معدل المحاولات (5 محاولات فاشلة / 5 دقائق لكل IP + معرّف دخول)
    لمنع هجمات تخمين كلمة المرور.
    """
    enforce_rate_limit(request, payload.identifier)

    user = (
        db.query(User)
        .filter(or_(User.email == payload.identifier, User.phone == payload.identifier))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="بيانات الدخول غير صحيحة")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="هذا الحساب معطّل، راجع الإدارة")

    clear_rate_limit(request, payload.identifier)

    token_data = {"sub": str(user.id), "role": user.role.name.value}
    record_audit_event(
        db,
        actor_id=user.id,
        action="login",
        entity_type="user",
        entity_id=user.id,
        branch_id=user.branch_id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token({"sub": str(user.id)}),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    """إصدار access token جديد باستخدام refresh token صالح"""
    try:
        data = decode_token(payload.refresh_token)
        if data.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="توكن التجديد غير صالح")
    except JWTError:
        raise HTTPException(status_code=401, detail="توكن التجديد غير صالح أو منتهي")

    user = db.query(User).filter(User.id == data.get("sub")).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="المستخدم غير موجود أو معطّل")

    token_data = {"sub": str(user.id), "role": user.role.name.value}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token({"sub": str(user.id)}),
    )

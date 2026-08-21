from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog, Notification
from app.models.role import RoleName
from app.schemas.audit import AuditLogOut, NotificationOut
from app.api.deps import require_roles, get_current_user, resolve_branch_scope
from app.models.user import User

router = APIRouter(prefix="/audit-log", tags=["سجل التدقيق"])


@router.get("", response_model=list[AuditLogOut])
def list_audit_log(
    branch_id: str | None = Query(None),
    entity_type: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    """
    سجل تدقيق للقراءة فقط - لا يوجد أي endpoint حذف أو تعديل عمدًا.
    مدير الفرع يرى فرعه فقط، الإدارة المركزية ترى الكل أو تفلتر بفرع.
    """
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(AuditLog)
    if effective_branch:
        query = query.filter(AuditLog.branch_id == effective_branch)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    return query.order_by(AuditLog.created_at.desc()).limit(200).all()


notifications_router = APIRouter(prefix="/notifications", tags=["الإشعارات"])


@notifications_router.get("", response_model=list[NotificationOut])
def list_my_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """إشعارات المستخدم الشخصية + الإشعارات العامة لفرعه (أو لكل الفروع إن كان إدارة مركزية)."""
    query = db.query(Notification).filter(
        (Notification.user_id == current_user.id) | (Notification.user_id.is_(None))
    )
    if current_user.role.name not in {RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT}:
        query = query.filter((Notification.branch_id == current_user.branch_id) | (Notification.branch_id.is_(None)))
    return query.order_by(Notification.created_at.desc()).limit(50).all()


@notifications_router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from fastapi import HTTPException

    n = db.query(Notification).filter(Notification.id == notification_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="الإشعار غير موجود")
    n.is_read = "true"
    db.commit()
    db.refresh(n)
    return n

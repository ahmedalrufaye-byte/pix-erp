from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.approval import ApprovalRequest, ApprovalStatus
from app.models.role import RoleName
from app.schemas.approval import ApprovalRequestOut, ApprovalDecisionRequest
from app.api.deps import require_roles, get_current_user, resolve_branch_scope
from app.models.user import User
from app.services.approval_service import decide_approval
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/approvals", tags=["طلبات الموافقة"])


@router.get("", response_model=list[ApprovalRequestOut])
def list_approvals(
    branch_id: str | None = Query(None),
    status: ApprovalStatus | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER)
    ),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(ApprovalRequest)
    if effective_branch:
        query = query.filter(ApprovalRequest.branch_id == effective_branch)
    if status:
        query = query.filter(ApprovalRequest.status == status)
    return query.order_by(ApprovalRequest.created_at.desc()).limit(100).all()


@router.post("/{request_id}/decide", response_model=ApprovalRequestOut)
def decide(
    request_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER)
    ),
):
    req = db.query(ApprovalRequest).filter(ApprovalRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="طلب الموافقة غير موجود")
    if current_user.role.name == RoleName.BRANCH_MANAGER and str(current_user.branch_id) != str(req.branch_id):
        raise HTTPException(status_code=403, detail="لا يمكنك البت بطلب موافقة فرع آخر")

    decide_approval(db, request=req, approve=payload.approve, decided_by_id=current_user.id, reason=payload.reason)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="approval.decide",
        entity_type="approval_request",
        entity_id=req.id,
        branch_id=req.branch_id,
        changes={"approved": payload.approve},
    )
    db.commit()
    db.refresh(req)
    return req

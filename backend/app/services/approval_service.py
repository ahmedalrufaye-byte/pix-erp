from decimal import Decimal

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.approval import ApprovalRequest, ApprovalStatus

# نسبة الخصم القصوى المسموحة بدون موافقة (10% من إجمالي الفاتورة قبل الخصم)
MAX_DISCOUNT_RATIO_WITHOUT_APPROVAL = Decimal("0.10")


def discount_requires_approval(subtotal: Decimal, discount: Decimal) -> bool:
    if subtotal <= 0:
        return False
    return (discount / subtotal) > MAX_DISCOUNT_RATIO_WITHOUT_APPROVAL


def create_approval_request(
    db: Session,
    *,
    kind: str,
    ref_type: str,
    ref_id,
    branch_id,
    requested_by_id,
    amount: Decimal | None = None,
) -> ApprovalRequest:
    req = ApprovalRequest(
        kind=kind,
        ref_type=ref_type,
        ref_id=ref_id,
        branch_id=branch_id,
        requested_by_id=requested_by_id,
        amount=amount,
        status=ApprovalStatus.PENDING,
    )
    db.add(req)
    db.flush()
    return req


def decide_approval(db: Session, *, request: ApprovalRequest, approve: bool, decided_by_id, reason: str | None = None) -> ApprovalRequest:
    from datetime import datetime, timezone

    if request.status != ApprovalStatus.PENDING:
        raise HTTPException(status_code=400, detail="تم البت بهذا الطلب مسبقًا")

    request.status = ApprovalStatus.APPROVED if approve else ApprovalStatus.REJECTED
    request.decided_by_id = decided_by_id
    request.decided_at = datetime.now(timezone.utc)
    if reason:
        request.reason = reason
    db.flush()
    return request

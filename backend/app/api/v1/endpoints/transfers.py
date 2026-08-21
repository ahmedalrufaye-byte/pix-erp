from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.transfer import BranchTransfer, BranchTransferItem, TransferStatus
from app.models.branch import Branch
from app.models.role import RoleName
from app.schemas.transfer import BranchTransferCreate, BranchTransferOut, TransferRejectRequest
from app.api.deps import require_permission, require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed, assert_warehouse_allowed
from app.models.user import User
from app.services.transfer_service import ship_transfer, receive_transfer
from app.services.numbering_service import generate_with_retry, run_with_number_retry
from app.services.audit_service import record_audit_event
from app.services.notification_service import notify
from app.models.audit import NotificationType

router = APIRouter(prefix="/transfers", tags=["التحويلات بين الفروع"])


def _branch_code(db: Session, branch_id) -> str:
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="الفرع غير موجود")
    return branch.code


def _visible_to(transfer: BranchTransfer, current_user: User) -> bool:
    if current_user.role.name in {RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT}:
        return True
    if not current_user.branch_id:
        return False
    return str(current_user.branch_id) in {str(transfer.from_branch_id), str(transfer.to_branch_id)}


@router.post("", response_model=BranchTransferOut, status_code=201)
def create_transfer(
    payload: BranchTransferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inventory.transfer")),
):
    """
    إنشاء طلب تحويل بضاعة بين فرعين (حالة PENDING). لا يمس المخزون بعد.
    فرع المصدر يجب أن يكون فرع المستخدم نفسه (لغير الإدارة المركزية).
    """
    assert_branch_allowed(payload.from_branch_id, current_user)
    assert_warehouse_allowed(db, payload.from_warehouse_id, current_user)

    if payload.from_branch_id == payload.to_branch_id:
        raise HTTPException(status_code=400, detail="لا يمكن التحويل لنفس الفرع")
    if not payload.items:
        raise HTTPException(status_code=400, detail="يجب إضافة صنف واحد على الأقل")

    items = [BranchTransferItem(product_id=i.product_id, quantity=i.quantity) for i in payload.items]

    def _create():
        number = generate_with_retry(db, model=BranchTransfer, prefix="TRF", branch_code=_branch_code(db, payload.from_branch_id))
        transfer = BranchTransfer(
            number=number,
            from_branch_id=payload.from_branch_id,
            from_warehouse_id=payload.from_warehouse_id,
            to_branch_id=payload.to_branch_id,
            to_warehouse_id=payload.to_warehouse_id,
            requested_by_id=current_user.id,
            status=TransferStatus.PENDING,
            note=payload.note,
            items=items,
        )
        db.add(transfer)
        db.flush()
        notify(
            db,
            title=f"طلب تحويل جديد {transfer.number}",
            body="بانتظار الموافقة",
            branch_id=payload.to_branch_id,
            type=NotificationType.TRANSFER_PENDING,
            ref_type="branch_transfer",
            ref_id=transfer.id,
        )
        record_audit_event(
            db, actor_id=current_user.id, action="transfer.create", entity_type="branch_transfer", entity_id=transfer.id, branch_id=payload.from_branch_id
        )
        db.commit()
        db.refresh(transfer)
        return transfer

    return run_with_number_retry(db, _create)


@router.get("", response_model=list[BranchTransferOut])
def list_transfers(
    branch_id: str | None = Query(None, description="فلترة كطرف مُرسِل أو مُستقبِل"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(BranchTransfer)
    if current_user.role.name not in {RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT}:
        my_branch = str(current_user.branch_id) if current_user.branch_id else None
        if not my_branch:
            return []
        query = query.filter((BranchTransfer.from_branch_id == my_branch) | (BranchTransfer.to_branch_id == my_branch))
    elif branch_id:
        query = query.filter((BranchTransfer.from_branch_id == branch_id) | (BranchTransfer.to_branch_id == branch_id))
    return query.order_by(BranchTransfer.created_at.desc()).limit(100).all()


def _get_transfer_or_404(db: Session, transfer_id: str, current_user: User, for_update: bool = False) -> BranchTransfer:
    """for_update=True يقفل الصف - استخدمها فقط بمسارات تغيّر حالة التحويل (تفادي قفل
    غير ضروري بعمليات القراءة البسيطة زي عرض تفاصيل تحويل)."""
    query = db.query(BranchTransfer).filter(BranchTransfer.id == transfer_id)
    if for_update:
        query = query.with_for_update()
    transfer = query.first()
    if not transfer:
        raise HTTPException(status_code=404, detail="التحويل غير موجود")
    if not _visible_to(transfer, current_user):
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الاطلاع على هذا التحويل")
    return transfer


@router.get("/{transfer_id}", response_model=BranchTransferOut)
def get_transfer(transfer_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return _get_transfer_or_404(db, transfer_id, current_user)


@router.post("/{transfer_id}/approve", response_model=BranchTransferOut)
def approve_transfer(
    transfer_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER)
    ),
):
    """يوافق مدير فرع الوجهة (أو الإدارة المركزية) على استقبال التحويل."""
    from datetime import datetime, timezone

    transfer = _get_transfer_or_404(db, transfer_id, current_user, for_update=True)
    if current_user.role.name == RoleName.BRANCH_MANAGER and str(current_user.branch_id) != str(transfer.to_branch_id):
        raise HTTPException(status_code=403, detail="فقط مدير فرع الوجهة يوافق على استقبال التحويل")
    if transfer.status != TransferStatus.PENDING:
        raise HTTPException(status_code=400, detail="التحويل ليس بحالة انتظار موافقة")

    transfer.status = TransferStatus.APPROVED
    transfer.approved_by_id = current_user.id
    transfer.approved_at = datetime.now(timezone.utc)
    record_audit_event(
        db, actor_id=current_user.id, action="transfer.approve", entity_type="branch_transfer", entity_id=transfer.id, branch_id=transfer.to_branch_id
    )
    db.commit()
    db.refresh(transfer)
    return transfer


@router.post("/{transfer_id}/reject", response_model=BranchTransferOut)
def reject_transfer(
    transfer_id: str,
    payload: TransferRejectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER)
    ),
):
    transfer = _get_transfer_or_404(db, transfer_id, current_user, for_update=True)
    if transfer.status not in {TransferStatus.PENDING, TransferStatus.APPROVED}:
        raise HTTPException(status_code=400, detail="لا يمكن رفض تحويل تم شحنه بالفعل")
    transfer.status = TransferStatus.REJECTED
    transfer.rejection_reason = payload.reason
    record_audit_event(
        db, actor_id=current_user.id, action="transfer.reject", entity_type="branch_transfer", entity_id=transfer.id, branch_id=transfer.to_branch_id
    )
    db.commit()
    db.refresh(transfer)
    return transfer


@router.post("/{transfer_id}/ship", response_model=BranchTransferOut)
def ship(
    transfer_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inventory.transfer")),
):
    """شحن التحويل: يخصم فعليًا من مخزون فرع المصدر. متاح فقط لفرع المصدر أو الإدارة المركزية."""
    transfer = _get_transfer_or_404(db, transfer_id, current_user, for_update=True)
    assert_branch_allowed(transfer.from_branch_id, current_user)

    ship_transfer(db, transfer=transfer, shipped_by_id=current_user.id)
    record_audit_event(
        db, actor_id=current_user.id, action="transfer.ship", entity_type="branch_transfer", entity_id=transfer.id, branch_id=transfer.from_branch_id
    )
    notify(
        db,
        title=f"تم شحن التحويل {transfer.number}",
        body="بانتظار الاستلام",
        branch_id=transfer.to_branch_id,
        type=NotificationType.TRANSFER_PENDING,
        ref_type="branch_transfer",
        ref_id=transfer.id,
    )
    db.commit()
    db.refresh(transfer)
    return transfer


@router.post("/{transfer_id}/receive", response_model=BranchTransferOut)
def receive(
    transfer_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("inventory.transfer")),
):
    """استلام التحويل: يضيف فعليًا لمخزون فرع الوجهة. متاح فقط لفرع الوجهة أو الإدارة المركزية."""
    transfer = _get_transfer_or_404(db, transfer_id, current_user, for_update=True)
    assert_branch_allowed(transfer.to_branch_id, current_user)

    receive_transfer(db, transfer=transfer, received_by_id=current_user.id)
    record_audit_event(
        db, actor_id=current_user.id, action="transfer.receive", entity_type="branch_transfer", entity_id=transfer.id, branch_id=transfer.to_branch_id
    )
    db.commit()
    db.refresh(transfer)
    return transfer

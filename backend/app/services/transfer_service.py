from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.transfer import BranchTransfer, TransferStatus
from app.models.inventory import StockMovementType
from app.services.inventory_service import apply_stock_movement


def ship_transfer(db: Session, *, transfer: BranchTransfer, shipped_by_id) -> BranchTransfer:
    """
    شحن التحويل: يخصم من مخزون المصدر فعليًا (TRANSFER_OUT) لكل صنف.
    البضاعة تصبح "بالطريق" - غير محسوبة بأي مخزن حتى الاستلام.
    """
    if transfer.status not in {TransferStatus.APPROVED, TransferStatus.PREPARING}:
        raise HTTPException(status_code=400, detail="التحويل يجب أن يكون معتمَدًا أو قيد التجهيز قبل الشحن")

    for item in transfer.items:
        apply_stock_movement(
            db,
            product_id=item.product_id,
            warehouse_id=transfer.from_warehouse_id,
            movement_type=StockMovementType.TRANSFER_OUT,
            quantity=item.quantity,
            ref_type="branch_transfer",
            ref_id=transfer.id,
            created_by_id=shipped_by_id,
        )

    transfer.status = TransferStatus.SHIPPED
    transfer.shipped_by_id = shipped_by_id
    transfer.shipped_at = datetime.now(timezone.utc)
    db.flush()
    return transfer


def receive_transfer(db: Session, *, transfer: BranchTransfer, received_by_id) -> BranchTransfer:
    """استلام التحويل: يضيف الكمية لمخزون الوجهة فعليًا (TRANSFER_IN) لكل صنف."""
    if transfer.status != TransferStatus.SHIPPED:
        raise HTTPException(status_code=400, detail="التحويل يجب أن يكون مشحونًا قبل تأكيد الاستلام")

    for item in transfer.items:
        apply_stock_movement(
            db,
            product_id=item.product_id,
            warehouse_id=transfer.to_warehouse_id,
            movement_type=StockMovementType.TRANSFER_IN,
            quantity=item.quantity,
            ref_type="branch_transfer",
            ref_id=transfer.id,
            created_by_id=received_by_id,
        )

    transfer.status = TransferStatus.RECEIVED
    transfer.received_by_id = received_by_id
    transfer.received_at = datetime.now(timezone.utc)
    db.flush()
    return transfer

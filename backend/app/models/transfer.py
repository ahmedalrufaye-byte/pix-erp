import enum
import uuid

from sqlalchemy import Column, String, Numeric, Enum, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class TransferStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    PREPARING = "PREPARING"
    SHIPPED = "SHIPPED"
    RECEIVED = "RECEIVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class BranchTransfer(Base):
    """
    تحويل بضاعة بين فرعين. دورة الحالة:
    PENDING -> APPROVED -> PREPARING -> SHIPPED -> RECEIVED (أو REJECTED/CANCELLED في أي مرحلة قبل الشحن).
    الخصم من مخزون المصدر يحدث عند SHIPPED فقط، والإضافة لمخزون الوجهة عند RECEIVED فقط -
    بهذا تبقى البضاعة "بالطريق" غير محسوبة في أي من المخزنين بين الشحن والاستلام.
    """

    __tablename__ = "branch_transfers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    number = Column(String(30), unique=True, nullable=False)
    from_branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    from_warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    to_branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    to_warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)

    status = Column(Enum(TransferStatus), default=TransferStatus.PENDING, nullable=False)
    requested_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    shipped_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    received_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    note = Column(String(255), nullable=True)
    rejection_reason = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True), nullable=True)
    shipped_at = Column(DateTime(timezone=True), nullable=True)
    received_at = Column(DateTime(timezone=True), nullable=True)

    items = relationship("BranchTransferItem", back_populates="transfer", cascade="all, delete-orphan")
    from_branch = relationship("Branch", foreign_keys=[from_branch_id])
    to_branch = relationship("Branch", foreign_keys=[to_branch_id])


class BranchTransferItem(Base):
    __tablename__ = "branch_transfer_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transfer_id = Column(UUID(as_uuid=True), ForeignKey("branch_transfers.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    quantity = Column(Numeric(14, 3), nullable=False)

    transfer = relationship("BranchTransfer", back_populates="items")
    product = relationship("Product")

import enum
import uuid

from sqlalchemy import Column, String, Numeric, Enum, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class ApprovalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ApprovalRequest(Base):
    """
    طلب موافقة عام (مثال أول: خصم فاتورة أعلى من الحد المسموح بدون موافقة).
    مصمم ليكون قابلاً لإعادة الاستخدام لأي عملية مستقبلية تحتاج اعتماد مدير.
    """

    __tablename__ = "approval_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    kind = Column(String(50), nullable=False)  # "invoice_discount" | ...
    ref_type = Column(String(50), nullable=False)
    ref_id = Column(UUID(as_uuid=True), nullable=False)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)
    requested_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    decided_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False)
    amount = Column(Numeric(14, 2), nullable=True)  # المبلغ محل الخلاف (مثلاً قيمة الخصم)
    reason = Column(String(255), nullable=True)  # سبب الرفض إن وُجد
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    decided_at = Column(DateTime(timezone=True), nullable=True)

    requested_by = relationship("User", foreign_keys=[requested_by_id])
    decided_by = relationship("User", foreign_keys=[decided_by_id])

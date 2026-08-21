import uuid

from sqlalchemy import Column, String, DateTime, ForeignKey, func, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class AuditLog(Base):
    """
    سجل تدقيق شامل غير قابل للحذف أو التعديل (Append-only) لكل عملية حساسة في النظام:
    من نفّذ العملية، متى، من أي IP، وما الذي تغيّر (before/after كـ JSON عند توفره).
    لا يوجد أي endpoint للحذف أو التعديل على هذا الجدول عمدًا.
    """

    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False)  # e.g. "user.create", "purchase.receive", "transfer.ship"
    entity_type = Column(String(50), nullable=False)  # e.g. "user", "purchase_order", "transfer"
    entity_id = Column(UUID(as_uuid=True), nullable=True)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)
    ip_address = Column(String(64), nullable=True)
    device_info = Column(String(255), nullable=True)
    changes = Column(JSON, nullable=True)  # {"before": {...}, "after": {...}} عند توفره
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    actor = relationship("User")


class NotificationType:
    LOW_STOCK = "LOW_STOCK"
    TRANSFER_PENDING = "TRANSFER_PENDING"
    APPROVAL_PENDING = "APPROVAL_PENDING"
    PURCHASE_RECEIVED = "PURCHASE_RECEIVED"
    GENERAL = "GENERAL"


class Notification(Base):
    """إشعار داخل النظام (In-app) لمستخدم أو لدور معيّن ضمن فرع. بدون Push خارجي في هذه المرحلة."""

    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)  # فارغ = إشعار عام لكل الإدارة المركزية
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)
    type = Column(String(50), nullable=False, default=NotificationType.GENERAL)
    title = Column(String(200), nullable=False)
    body = Column(String(500), nullable=True)
    ref_type = Column(String(50), nullable=True)
    ref_id = Column(UUID(as_uuid=True), nullable=True)
    is_read = Column(String(5), nullable=False, default="false")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

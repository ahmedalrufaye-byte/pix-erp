import uuid

from sqlalchemy import Column, String, Numeric, Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class Supplier(Base):
    """
    مورّد - مع رصيد ذمم دائنة (balance) يزيد عند استلام مشتريات وينقص عند الدفع أو المرتجعات.
    balance موجب = الشركة مدينة للمورد بهذا المبلغ.
    """

    __tablename__ = "suppliers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=True)
    email = Column(String(150), nullable=True)
    address = Column(String(255), nullable=True)
    balance = Column(Numeric(14, 2), default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SupplierPayment(Base):
    """دفعة فعلية لمورّد (تسديد كامل أو جزئي لذمة دائنة) - كل دفعة تُنشئ قيدًا محاسبيًا
    مستقلاً (ذمم الموردين مدين / الصندوق دائن) وتُنقص balance المورد تلقائيًا."""

    __tablename__ = "supplier_payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    supplier_id = Column(UUID(as_uuid=True), ForeignKey("suppliers.id"), nullable=False)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    payment_method = Column(String(20), nullable=False, default="CASH")
    note = Column(String(255), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    paid_at = Column(DateTime(timezone=True), server_default=func.now())

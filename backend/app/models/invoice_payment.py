"""
ملاحظة دمج: عدّل استيراد Base وأسماء الجداول (invoices, users) لتطابق
مشروعك الفعلي - افترضت أسماء "invoices" و"sales_invoices" كاحتمالين، أكّد
لي الاسم الصحيح عندك إذا اختلف عند التطبيق الفعلي.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base  # عدّل المسار حسب مشروعك


class InvoicePayment(Base):
    """
    دفعة تسديد واحدة على فاتورة بيع آجلة.
    فاتورة واحدة يمكن أن يكون لها عدة دفعات (تسديد على دفعات).
    """
    __tablename__ = "invoice_payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)  # عدّل اسم الجدول لو مختلف

    amount = Column(Numeric(18, 2), nullable=False)
    payment_date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    payment_method = Column(String(20), nullable=False, default="cash")  # cash | bank
    notes = Column(Text, nullable=True)

    journal_entry_id = Column(UUID(as_uuid=True), ForeignKey("journal_entries.id"), nullable=True)
    cash_transaction_id = Column(UUID(as_uuid=True), ForeignKey("cash_transactions.id"), nullable=True)

    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    invoice = relationship("Invoice", back_populates="payments")  # عدّل اسم علاقة الفاتورة لو مختلف

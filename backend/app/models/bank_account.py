import uuid

from sqlalchemy import Column, String, Boolean, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class BankAccount(Base):
    """حساب بنكي أو خزينة - كل حساب مرتبط بحساب فعلي مستقل بدليل الحسابات (account_id،
    ابن جديد تحت "1110" - نفس أب 11101/11102 الحاليين، بدون أي مساس بهما) ويحمل رصيدًا
    حقيقيًا مُرحَّلاً محاسبيًا (balance)، لا وصفيًا - يتيح تقارير مالية لكل حساب بمفرده."""

    __tablename__ = "bank_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    account_type = Column(String(20), nullable=False, default="BANK")  # BANK أو SAFE
    bank_name = Column(String(150), nullable=True)
    account_number = Column(String(50), nullable=True)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)
    notes = Column(String(255), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)  # حساب فعلي مستقل بدليل الحسابات
    balance = Column(Numeric(14, 2), nullable=False, default=0)  # رصيد حقيقي مُرحَّل، لا وصفي

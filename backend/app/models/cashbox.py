import enum
import uuid

from sqlalchemy import Column, String, Numeric, Enum, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class CashTransactionType(str, enum.Enum):
    RECEIPT = "RECEIPT"          # قبض (بيع نقدي، تحصيل ذمم...)
    PAYMENT = "PAYMENT"          # صرف (مصروف، دفعة لمورد...)
    TRANSFER_IN = "TRANSFER_IN"  # تحويل نقدي وارد من صندوق فرع آخر
    TRANSFER_OUT = "TRANSFER_OUT"  # تحويل نقدي صادر لصندوق فرع آخر


IN_CASH_TYPES = {CashTransactionType.RECEIPT, CashTransactionType.TRANSFER_IN}


class Cashbox(Base):
    """صندوق نقدي واحد لكل فرع، يُنشأ تلقائيًا عند إنشاء الفرع."""

    __tablename__ = "cashboxes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), unique=True, nullable=False)
    balance = Column(Numeric(14, 2), nullable=False, default=0)

    branch = relationship("Branch")


class CashTransaction(Base):
    """سجل حركات الصندوق - بنفس نمط StockMovement (balance_before/after) لضمان قابلية التتبع الكاملة."""

    __tablename__ = "cash_transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cashbox_id = Column(UUID(as_uuid=True), ForeignKey("cashboxes.id"), nullable=True)  # فارغ لحركات الحسابات البنكية/الخزائن (ref_type="bank_account")
    type = Column(Enum(CashTransactionType), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)  # دائمًا موجب
    balance_before = Column(Numeric(14, 2), nullable=False)
    balance_after = Column(Numeric(14, 2), nullable=False)
    memo = Column(String(255), nullable=True)
    ref_type = Column(String(30), nullable=True)  # "invoice" | "expense" | "branch_transfer" | "manual"
    ref_id = Column(UUID(as_uuid=True), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    cashbox = relationship("Cashbox")

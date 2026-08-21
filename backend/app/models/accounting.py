import enum
import uuid

from sqlalchemy import Column, String, Numeric, Enum, ForeignKey, DateTime, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class AccountType(str, enum.Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    REVENUE = "REVENUE"
    EXPENSE = "EXPENSE"


class Account(Base):
    __tablename__ = "accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    type = Column(Enum(AccountType), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    # يميّز بين حساب إجمالي (تجميعي بالتقارير فقط، لا تُسجَّل عليه قيود مباشرة)
    # وحساب جزئي فعلي تُرحَّل إليه القيود - متوافق مع هيكلية دليل الحسابات الموحد العراقي
    is_postable = Column(Boolean, nullable=False, default=True, server_default="true")

    lines = relationship("JournalEntryLine", back_populates="account")


class AccountingPeriod(Base):
    """فترة محاسبية (شهر) - status=CLOSED يمنع أي قيد يدوي جديد بتاريخ ضمنها.
    القيود التلقائية (فواتير/مشتريات/مصروفات/رواتب) بتاريخ "الآن" دائمًا فما تتأثر
    بإغلاق فترة ماضية - الإغلاق يخص القيود اليدوية المؤرَّخة يدويًا تحديدًا."""

    __tablename__ = "accounting_periods"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    period_label = Column(String(7), unique=True, nullable=False)  # "YYYY-MM"
    status = Column(String(20), nullable=False, default="OPEN")
    closed_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    memo = Column(String(255), nullable=True)
    ref_type = Column(String(30), nullable=True)  # "invoice" | "expense" | "manual"
    ref_id = Column(UUID(as_uuid=True), nullable=True)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    date = Column(DateTime(timezone=True), server_default=func.now())

    lines = relationship("JournalEntryLine", back_populates="journal_entry", cascade="all, delete-orphan")


class JournalEntryLine(Base):
    __tablename__ = "journal_entry_lines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    journal_entry_id = Column(UUID(as_uuid=True), ForeignKey("journal_entries.id"), nullable=False)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    cost_center_id = Column(UUID(as_uuid=True), ForeignKey("cost_centers.id"), nullable=True)
    debit = Column(Numeric(14, 2), nullable=False, default=0)
    credit = Column(Numeric(14, 2), nullable=False, default=0)

    journal_entry = relationship("JournalEntry", back_populates="lines")
    account = relationship("Account", back_populates="lines")
    cost_center = relationship("CostCenter")

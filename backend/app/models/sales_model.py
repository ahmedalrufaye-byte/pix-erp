import enum
import uuid

from sqlalchemy import Column, String, Numeric, Enum, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class InvoiceStatus(str, enum.Enum):
    UNPAID = "UNPAID"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


class PaymentMethod(str, enum.Enum):
    CASH = "CASH"
    CARD = "CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    CREDIT = "CREDIT"  # آجل


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    number = Column(String(30), unique=True, nullable=False)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=True)
    salesperson_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.UNPAID)
    payment_method = Column(Enum(PaymentMethod), default=PaymentMethod.CASH)

    subtotal = Column(Numeric(14, 2), nullable=False, default=0)
    discount = Column(Numeric(14, 2), nullable=False, default=0)
    tax_total = Column(Numeric(14, 2), nullable=False, default=0)
    total = Column(Numeric(14, 2), nullable=False, default=0)
    paid_amount = Column(Numeric(14, 2), nullable=False, default=0)

    issue_date = Column(DateTime(timezone=True), server_default=func.now())
    due_date = Column(DateTime(timezone=True), nullable=True)
    notes = Column(String(1000), nullable=True)
    # وصفية بحتة - تُطبع على الفاتورة فقط للعميل، لا تدخل بأي حساب محاسبي داخلي (يبقى IQD حصرًا)
    currency = Column(String(3), nullable=False, default="IQD", server_default="IQD")
    exchange_rate = Column(Numeric(12, 4), nullable=False, default=1, server_default="1")

    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("InvoicePayment", back_populates="invoice", cascade="all, delete-orphan")
    branch = relationship("Branch")
    customer = relationship("Customer")


class InvoicePayment(Base):
    """دفعة تسديد فعلية على فاتورة (كاملة أو جزئية) - كل دفعة تُنشئ قيدًا محاسبيًا مستقلًا
    (الصندوق مدين / ذمم العملاء دائن) وتُحدِّث paid_amount وحالة الفاتورة تلقائيًا."""

    __tablename__ = "invoice_payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    payment_method = Column(Enum(PaymentMethod), default=PaymentMethod.CASH, nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    paid_at = Column(DateTime(timezone=True), server_default=func.now())

    invoice = relationship("Invoice", back_populates="payments")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)

    quantity = Column(Numeric(14, 3), nullable=False)
    unit_price = Column(Numeric(14, 2), nullable=False)  # سعر البيع - لا يحتوي أبدًا سعر التكلفة
    tax_rate = Column(Numeric(5, 2), nullable=False, default=0)
    discount_percent = Column(Numeric(5, 2), nullable=False, default=0, server_default="0")
    description = Column(String(255), nullable=True)
    total = Column(Numeric(14, 2), nullable=False)

    invoice = relationship("Invoice", back_populates="items")
    product = relationship("Product")


class SalesReturnStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class SalesReturn(Base):
    """
    مرتجع بيع - يعيد الكمية للمخزون (RETURN_IN) وينشئ قيدًا محاسبيًا عكسيًا للفاتورة الأصلية.
    مرتبط إجباريًا بفاتورة أصلية موجودة لمنع مرتجعات وهمية بدون بيع فعلي.
    """

    __tablename__ = "sales_returns"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    number = Column(String(30), unique=True, nullable=False)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    status = Column(Enum(SalesReturnStatus), default=SalesReturnStatus.CONFIRMED, nullable=False)
    total = Column(Numeric(14, 2), nullable=False, default=0)
    reason = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    items = relationship("SalesReturnItem", back_populates="sales_return", cascade="all, delete-orphan")
    invoice = relationship("Invoice")


class SalesReturnItem(Base):
    __tablename__ = "sales_return_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sales_return_id = Column(UUID(as_uuid=True), ForeignKey("sales_returns.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    quantity = Column(Numeric(14, 3), nullable=False)
    unit_price = Column(Numeric(14, 2), nullable=False)
    total = Column(Numeric(14, 2), nullable=False)
    reason = Column(String(255), nullable=True)

    sales_return = relationship("SalesReturn", back_populates="items")
    product = relationship("Product")

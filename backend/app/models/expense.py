import uuid

from sqlalchemy import Column, String, Numeric, ForeignKey, DateTime, Boolean, func
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class ExpenseCategory(Base):
    """فئة مصروف (رئيسية أو فرعية) - كل فئة مربوطة بحساب محاسبي (account_code)، والفئات
    الفرعية تشير لفئتها الأم عبر parent_id. الفئات الفرعية عادة تشارك نفس account_code
    لأمها إلا لو احتاجت تفصيلاً محاسبيًا أدق مستقبلاً."""

    __tablename__ = "expense_categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    account_code = Column(String(20), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("expense_categories.id"), nullable=True)


class CostCenter(Base):
    """مركز تكلفة (مثلاً: النقل، الإدارة، المستودع) - اختياري لكل مصروف، يتيح لاحقًا
    تقارير مثل \"كم تكلفة قسم النقل هذا الشهر؟\" بمعزل عن التصنيف المحاسبي نفسه."""

    __tablename__ = "cost_centers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=True)


class ExpenseVendor(Base):
    """جهة مصروف (محطة وقود، ورشة صيانة، شركة اتصالات...) - كيان مستقل تمامًا عن موردي
    المشتريات (Supplier)؛ حتى لو تطابق الاسم أحيانًا لشركة تتعامل بالمجالين معًا، لا يوجد
    أي ربط تلقائي بين الجدولين - كل جهة تُضاف يدويًا هنا بمعزل عن قائمة موردي المشتريات."""

    __tablename__ = "expense_vendors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=True)
    address = Column(String(255), nullable=True)


class Expense(Base):
    """مصروف تشغيلي (إيجار، رواتب، وقود...) - يُنشئ قيدًا محاسبيًا (حساب المصروف مدين/
    الصندوق دائن) وينقص رصيد صندوق الفرع فعليًا، بنفس نمط الفواتير وأوامر الشراء.
    حالة APPROVED تُرحَّل محاسبيًا فورًا؛ DRAFT تُسجَّل فقط بانتظار الاعتماد."""

    __tablename__ = "expenses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    number = Column(String(30), unique=True, nullable=True)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    category_code = Column(String(20), nullable=False)  # كود الحساب المباشر (يُشتق من الفئة عادة)
    category_id = Column(UUID(as_uuid=True), ForeignKey("expense_categories.id"), nullable=True)
    supplier_id = Column(UUID(as_uuid=True), ForeignKey("suppliers.id"), nullable=True)  # قديم - لم يعد يُستخدَم بالواجهة
    expense_vendor_id = Column(UUID(as_uuid=True), ForeignKey("expense_vendors.id"), nullable=True)
    cost_center_id = Column(UUID(as_uuid=True), ForeignKey("cost_centers.id"), nullable=True)
    amount = Column(Numeric(14, 2), nullable=False)
    description = Column(String(500), nullable=True)
    receipt_number = Column(String(50), nullable=True)
    document_type = Column(String(30), nullable=False, default="RECEIPT")  # نوع المستند الداعم للصرف
    payment_method = Column(String(20), nullable=False, default="CASH")
    status = Column(String(20), nullable=False, default="APPROVED")  # DRAFT أو APPROVED
    approved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    expense_date = Column(DateTime(timezone=True), server_default=func.now())
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)


class RecurringExpense(Base):
    """قالب مصروف متكرر (إيجار شهري، اشتراك برنامج...) - يظهر بقائمة يدوية، والمستخدم
    يضغط \"إنشاء دفعة هذا الشهر\" لتوليد مصروف فعلي منه (لا يوجد جدولة تلقائية خلفية بعد)."""

    __tablename__ = "recurring_expenses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    category_id = Column(UUID(as_uuid=True), ForeignKey("expense_categories.id"), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    frequency_label = Column(String(50), nullable=False, default="شهري")
    description = Column(String(500), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

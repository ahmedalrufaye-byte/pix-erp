import enum
import uuid

from sqlalchemy import Column, String, Numeric, Enum, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class StockMovementType(str, enum.Enum):
    PURCHASE_IN = "PURCHASE_IN"          # إدخال من مشتريات
    ADJUSTMENT_IN = "ADJUSTMENT_IN"      # تسوية جرد بالزيادة
    TRANSFER_IN = "TRANSFER_IN"          # تحويل وارد من فرع
    SALE_OUT = "SALE_OUT"                # صرف بيع
    TRANSFER_OUT = "TRANSFER_OUT"        # تحويل صادر لفرع
    DAMAGE_OUT = "DAMAGE_OUT"            # إتلاف
    ADJUSTMENT_OUT = "ADJUSTMENT_OUT"    # تسوية جرد بالنقص
    RETURN_IN = "RETURN_IN"              # مرتجع بيع
    RETURN_OUT = "RETURN_OUT"            # مرتجع شراء


IN_TYPES = {
    StockMovementType.PURCHASE_IN,
    StockMovementType.ADJUSTMENT_IN,
    StockMovementType.TRANSFER_IN,
    StockMovementType.RETURN_IN,
}


class StockLevel(Base):
    """الرصيد الحالي لكل منتج في كل مخزن - يُحدَّث تلقائيًا مع كل حركة"""

    __tablename__ = "stock_levels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    quantity = Column(Numeric(14, 3), nullable=False, default=0)


class StockMovement(Base):
    """سجل كل حركة مخزون - يُستخدم أيضًا كـ Audit Trail لتاريخ المخزون"""

    __tablename__ = "stock_movements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)
    type = Column(Enum(StockMovementType), nullable=False)
    quantity = Column(Numeric(14, 3), nullable=False)  # دائمًا موجبة، النوع (IN/OUT) يحدد الاتجاه
    unit_cost = Column(Numeric(14, 2), nullable=False, default=0)
    balance_before = Column(Numeric(14, 3), nullable=False)
    balance_after = Column(Numeric(14, 3), nullable=False)
    ref_type = Column(String(30), nullable=True)  # "invoice" | "purchase_order" | "count"
    ref_id = Column(UUID(as_uuid=True), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    product = relationship("Product")
    warehouse = relationship("Warehouse")

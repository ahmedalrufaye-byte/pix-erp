import uuid

from sqlalchemy import Column, String, Boolean, Numeric, Integer, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("categories.id"), nullable=True)

    products = relationship("Product", back_populates="category")


class Unit(Base):
    __tablename__ = "units"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), nullable=False)  # قطعة، كرتون، كيلوغرام...

    products = relationship("Product", back_populates="unit")


class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    sku = Column(String(50), unique=True, nullable=False)
    barcode = Column(String(50), unique=True, nullable=True)

    category_id = Column(UUID(as_uuid=True), ForeignKey("categories.id"), nullable=True)
    unit_id = Column(UUID(as_uuid=True), ForeignKey("units.id"), nullable=True)
    primary_supplier_id = Column(UUID(as_uuid=True), ForeignKey("suppliers.id"), nullable=True)

    weight = Column(Numeric(10, 3), nullable=True)
    sell_price = Column(Numeric(14, 2), nullable=False, default=0)
    cost_price = Column(Numeric(14, 2), nullable=False, default=0)  # لا يُعاد هذا الحقل في استجابات API لأدوار المبيعات
    tax_rate = Column(Numeric(5, 2), nullable=False, default=0)
    reorder_point = Column(Integer, default=0)  # الحد الأدنى للمخزون

    image_url = Column(String(500), nullable=True)
    description = Column(String(1000), nullable=True)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    category = relationship("Category", back_populates="products")
    unit = relationship("Unit", back_populates="products")

import uuid

from sqlalchemy import Column, String, Boolean, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Branch(Base):
    """فرع تابع للشركة (المقر الرئيسي هو فرع أيضًا بعلامة is_headquarters)"""

    __tablename__ = "branches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    code = Column(String(20), unique=True, nullable=False)
    address = Column(String(255), nullable=True)
    governorate = Column(String(100), nullable=True)  # المحافظة
    phone = Column(String(30), nullable=True)
    is_headquarters = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    warehouses = relationship("Warehouse", back_populates="branch")
    users = relationship("User", back_populates="branch")


class Warehouse(Base):
    """مخزن تابع لفرع معيّن. كل فرع يملك مخزنًا افتراضيًا واحدًا على الأقل."""

    __tablename__ = "warehouses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    branch_id = Column(UUID(as_uuid=True), ForeignKey("branches.id"), nullable=False)
    name = Column(String(150), nullable=False)
    is_default = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)

    branch = relationship("Branch", back_populates="warehouses")

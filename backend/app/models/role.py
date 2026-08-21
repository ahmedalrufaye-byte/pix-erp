import enum
import uuid

from sqlalchemy import Column, String, ForeignKey, Enum, Table
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class RoleName(str, enum.Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    GENERAL_MANAGER = "GENERAL_MANAGER"
    ACCOUNTANT = "ACCOUNTANT"
    BRANCH_MANAGER = "BRANCH_MANAGER"
    SALES_EMPLOYEE = "SALES_EMPLOYEE"
    WAREHOUSE_EMPLOYEE = "WAREHOUSE_EMPLOYEE"


# جدول ربط متعدد-لمتعدد بين الأدوار والصلاحيات
role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", UUID(as_uuid=True), ForeignKey("roles.id"), primary_key=True),
    Column("permission_id", UUID(as_uuid=True), ForeignKey("permissions.id"), primary_key=True),
)


class Permission(Base):
    """
    صلاحية دقيقة، مثال: sales.create, products.view_cost_price, reports.view_all_branches
    """

    __tablename__ = "permissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(100), unique=True, nullable=False)  # e.g. "products.view_cost_price"
    description = Column(String(255), nullable=True)

    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")


class Role(Base):
    __tablename__ = "roles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Enum(RoleName), unique=True, nullable=False)
    label_ar = Column(String(100), nullable=False)  # اسم الدور بالعربية للعرض في الواجهة

    permissions = relationship("Permission", secondary=role_permissions, back_populates="roles")
    users = relationship("User", back_populates="role")

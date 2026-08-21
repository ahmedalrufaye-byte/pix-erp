"""جهات مصروفات (Expense Vendors) - كيان مستقل تمامًا عن موردي المشتريات (Supplier)،
لأن مورّد المصروف (محطة وقود، ورشة صيانة...) مفهوم مختلف عن مورّد بضاعة، حتى لو تطابق
الاسم أحيانًا. عمود expense_vendor_id جديد على expenses، supplier_id القديم يبقى
موجودًا (غير مستخدَم بالواجهة بعد الآن) حفاظًا على أي بيانات قديمة محتملة.

Revision ID: 0013_expense_vendors
Revises: 0012_expense_number_doctype
Create Date: 2026-08-18
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0013_expense_vendors"
down_revision = "0012_expense_number_doctype"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if not inspector.has_table("expense_vendors"):
        op.create_table(
            "expense_vendors",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(150), nullable=False),
            sa.Column("phone", sa.String(30), nullable=True),
            sa.Column("address", sa.String(255), nullable=True),
        )

    existing_columns = {c["name"] for c in inspector.get_columns("expenses")}
    if "expense_vendor_id" not in existing_columns:
        op.add_column(
            "expenses",
            sa.Column("expense_vendor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("expense_vendors.id"), nullable=True),
        )


def downgrade() -> None:
    op.drop_column("expenses", "expense_vendor_id")
    op.drop_table("expense_vendors")

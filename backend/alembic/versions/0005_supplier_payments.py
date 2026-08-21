"""إنشاء جدول supplier_payments لتتبّع دفعات المشتريات للموردين - جدول جديد بحت، لا يمس أي جدول موجود.

Revision ID: 0005_supplier_payments
Revises: 0004_invoice_payments
Create Date: 2026-08-16
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_supplier_payments"
down_revision = "0004_invoice_payments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "supplier_payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("supplier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("suppliers.id"), nullable=False),
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("payment_method", sa.String(20), nullable=False, server_default="CASH"),
        sa.Column("note", sa.String(255), nullable=True),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("supplier_payments")

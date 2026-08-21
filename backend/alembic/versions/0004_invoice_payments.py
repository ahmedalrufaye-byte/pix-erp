"""إنشاء جدول invoice_payments لتتبّع دفعات تسديد الفواتير - جدول جديد بحت، لا يمس أي جدول موجود.

Revision ID: 0004_invoice_payments
Revises: 0003_po_discount_note
Create Date: 2026-08-16
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_invoice_payments"
down_revision = "0003_po_discount_note"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "invoice_payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("invoices.id"), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "payment_method",
            postgresql.ENUM("CASH", "CARD", "BANK_TRANSFER", "CREDIT", name="paymentmethod", create_type=False),
            nullable=False,
            server_default="CASH",
        ),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("invoice_payments")

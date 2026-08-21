"""إضافة عمودي discount (خصم) و note (ملاحظات) لأوامر الشراء - إضافية بحتة، لا تمس بيانات موجودة.

Revision ID: 0003_po_discount_note
Revises: 0002_iraqi_coa_is_postable
Create Date: 2026-08-16
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_po_discount_note"
down_revision = "0002_iraqi_coa_is_postable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "purchase_orders",
        sa.Column("discount", sa.Numeric(14, 2), nullable=False, server_default="0"),
    )
    op.add_column("purchase_orders", sa.Column("note", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("purchase_orders", "note")
    op.drop_column("purchase_orders", "discount")

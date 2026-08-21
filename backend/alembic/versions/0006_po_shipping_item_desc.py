"""إضافة عمود shipping لأوامر الشراء وعمود description لأصنافها - إضافية بحتة.

Revision ID: 0006_po_shipping_item_desc
Revises: 0005_supplier_payments
Create Date: 2026-08-16
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_po_shipping_item_desc"
down_revision = "0005_supplier_payments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "purchase_orders",
        sa.Column("shipping", sa.Numeric(14, 2), nullable=False, server_default="0"),
    )
    op.add_column(
        "purchase_order_items",
        sa.Column("description", sa.String(255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("purchase_order_items", "description")
    op.drop_column("purchase_orders", "shipping")

"""إضافة عمود reason (سبب الإرجاع) لكل صنف بمرتجعات البيع والشراء - إضافية بحتة، لا تمس بيانات موجودة.

Revision ID: 0007_return_item_reason
Revises: 0006_po_shipping_item_desc
Create Date: 2026-08-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_return_item_reason"
down_revision = "0006_po_shipping_item_desc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("sales_return_items", sa.Column("reason", sa.String(255), nullable=True))
    op.add_column("purchase_return_items", sa.Column("reason", sa.String(255), nullable=True))


def downgrade() -> None:
    op.drop_column("purchase_return_items", "reason")
    op.drop_column("sales_return_items", "reason")

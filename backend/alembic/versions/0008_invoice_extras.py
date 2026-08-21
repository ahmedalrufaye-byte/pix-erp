"""إضافة due_date وnotes للفواتير، وdescription وdiscount_percent لأصنافها - إضافية بحتة.

Revision ID: 0008_invoice_extras
Revises: 0007_return_item_reason
Create Date: 2026-08-18
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_invoice_extras"
down_revision = "0007_return_item_reason"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("invoices", sa.Column("due_date", sa.DateTime(timezone=True), nullable=True))
    op.add_column("invoices", sa.Column("notes", sa.String(1000), nullable=True))
    op.add_column("invoice_items", sa.Column("description", sa.String(255), nullable=True))
    op.add_column(
        "invoice_items",
        sa.Column("discount_percent", sa.Numeric(5, 2), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("invoice_items", "discount_percent")
    op.drop_column("invoice_items", "description")
    op.drop_column("invoices", "notes")
    op.drop_column("invoices", "due_date")

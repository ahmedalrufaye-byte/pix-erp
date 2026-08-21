"""إضافة عمودي currency وexchange_rate للفواتير - وصفية بحتة (توثّق العملة وسعر الصرف
على المستند فقط)، لا تغيّر منطق المحاسبة الداخلي الذي يبقى بالدينار العراقي حصرًا.

Revision ID: 0009_invoice_currency
Revises: 0008_invoice_extras
Create Date: 2026-08-18
"""
from alembic import op
import sqlalchemy as sa

revision = "0009_invoice_currency"
down_revision = "0008_invoice_extras"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "invoices",
        sa.Column("currency", sa.String(3), nullable=False, server_default="IQD"),
    )
    op.add_column(
        "invoices",
        sa.Column("exchange_rate", sa.Numeric(12, 4), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_column("invoices", "exchange_rate")
    op.drop_column("invoices", "currency")

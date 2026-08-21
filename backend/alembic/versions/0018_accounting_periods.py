"""الفترات المحاسبية (Accounting Periods) - يقدر المحاسب/الإدارة يغلق فترة (شهر) بعد
إقفال حساباته، فيُمنع أي قيد يدوي جديد بتاريخ ضمن تلك الفترة (إلا بصلاحية خاصة جدًا -
SUPER_ADMIN فقط، عبر إعادة فتح الفترة صراحة أولاً). القيود التلقائية (فواتير، مشتريات،
مصروفات، رواتب) تبقى بتاريخ "الآن" دائمًا كما هي، فما تتأثر بإغلاق فترة ماضية.

Revision ID: 0018_accounting_periods
Revises: 0017_missing_indexes
Create Date: 2026-08-20
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0018_accounting_periods"
down_revision = "0017_missing_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if not inspector.has_table("accounting_periods"):
        op.create_table(
            "accounting_periods",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("period_label", sa.String(7), unique=True, nullable=False),  # "YYYY-MM"
            sa.Column("status", sa.String(20), nullable=False, server_default="OPEN"),  # OPEN أو CLOSED
            sa.Column("closed_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    op.drop_table("accounting_periods")

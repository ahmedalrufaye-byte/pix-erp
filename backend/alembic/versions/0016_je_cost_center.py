"""ربط مركز التكلفة بسطر القيد نفسه (JournalEntryLine.cost_center_id) - يتيح استخراج
"تكلفة مركز النقل" مباشرة من الأستاذ العام بدل المرور بجدول وسيط. إضافية بحتة، بدون
أي مساس ببيانات موجودة. محمية بتحقق IF NOT EXISTS احتياطًا.

Revision ID: 0016_je_cost_center
Revises: 0015_hr_payroll
Create Date: 2026-08-19
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0016_je_cost_center"
down_revision = "0015_hr_payroll"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_columns = {c["name"] for c in inspector.get_columns("journal_entry_lines")}
    if "cost_center_id" not in existing_columns:
        op.add_column(
            "journal_entry_lines",
            sa.Column("cost_center_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cost_centers.id"), nullable=True),
        )


def downgrade() -> None:
    op.drop_column("journal_entry_lines", "cost_center_id")

"""إضافة رقم مستند (number) ونوع المستند الداعم (document_type) للمصروفات - إضافية
بحتة. أيضًا نجعل number فريدًا (unique) بعد تعبئة الصفوف الموجودة إن وُجدت.

Revision ID: 0012_expense_number_doctype
Revises: 0011_expense_categories
Create Date: 2026-08-18
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_expense_number_doctype"
down_revision = "0011_expense_categories"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("expenses", sa.Column("number", sa.String(30), nullable=True))
    op.add_column(
        "expenses",
        sa.Column("document_type", sa.String(30), nullable=False, server_default="RECEIPT"),
    )

    # لو فيه صفوف موجودة سابقًا بدون رقم (من الإصدار المبسّط الأول)، نعبّيها برقم مؤقت
    # فريد قبل ما نضيف قيد unique - حتى لا يفشل القيد على صفوف NULL/مكرَّرة
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id FROM expenses WHERE number IS NULL")).fetchall()
    for i, row in enumerate(rows):
        conn.execute(
            sa.text("UPDATE expenses SET number = :num WHERE id = :id"),
            {"num": f"EXP-LEGACY-{i + 1:04d}", "id": row[0]},
        )

    op.create_unique_constraint("uq_expenses_number", "expenses", ["number"])


def downgrade() -> None:
    op.drop_constraint("uq_expenses_number", "expenses", type_="unique")
    op.drop_column("expenses", "document_type")
    op.drop_column("expenses", "number")

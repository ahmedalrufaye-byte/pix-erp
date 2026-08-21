"""وحدة المصروفات: جدول expenses جديد + 7 حسابات مصروفات إضافية (وقود/طعام وضيافة/
لوازم ومهمات/أجور يومية/اتصالات وإنترنت/مواصلات ونقل/مصروفات أخرى) تحت الحساب الأب
الموجود أصلاً "321" - إضافية بحتة، لا تمس أي بيانات موجودة.

Revision ID: 0010_expenses
Revises: 0009_invoice_currency
Create Date: 2026-08-18
"""
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0010_expenses"
down_revision = "0009_invoice_currency"
branch_labels = None
depends_on = None

NEW_EXPENSE_ACCOUNTS = [
    ("32106", "وقود"),
    ("32107", "طعام وضيافة"),
    ("32108", "لوازم ومهمات"),
    ("32109", "أجور يومية"),
    ("32110", "اتصالات وإنترنت"),
    ("32111", "مواصلات ونقل"),
    ("32112", "مصروفات أخرى"),
]


def upgrade() -> None:
    conn = op.get_bind()

    # الحساب الأب "321" (المصروفات التشغيلية) مزروع أصلاً بالبذر السابق - نجيب معرّفه الحقيقي
    parent_id = conn.execute(sa.text("SELECT id FROM accounts WHERE code = '321'")).scalar()

    for code, name in NEW_EXPENSE_ACCOUNTS:
        exists = conn.execute(sa.text("SELECT 1 FROM accounts WHERE code = :code"), {"code": code}).first()
        if exists:
            continue
        conn.execute(
            sa.text(
                "INSERT INTO accounts (id, code, name, type, parent_id, is_postable) "
                "VALUES (:id, :code, :name, 'EXPENSE', :parent_id, true)"
            ),
            {"id": str(uuid.uuid4()), "code": code, "name": name, "parent_id": parent_id},
        )

    op.create_table(
        "expenses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
        sa.Column("category_code", sa.String(20), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("expense_date", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("expenses")
    conn = op.get_bind()
    codes = tuple(code for code, _ in NEW_EXPENSE_ACCOUNTS)
    conn.execute(sa.text("DELETE FROM accounts WHERE code IN :codes").bindparams(sa.bindparam("codes", expanding=True)), {"codes": codes})

"""إنشاء جدول bank_accounts (إن لم يكن موجودًا أصلاً على القاعدة الفعلية) + ربط كل
حساب بنكي/خزينة بحساب حقيقي مستقل بدليل الحسابات (child جديد تحت "1110" - نفس أب
11101/11102 الحاليين، بدون أي مساس بهما) + رصيد حقيقي مُرحَّل. كل خطوة هنا محمية
بتحقق مسبق (IF NOT EXISTS بمستوى الجدول/العمود) لأن الحالة الفعلية على القاعدة غير
مؤكدة 100% وقت كتابة هذا الترحيل - آمن للتشغيل بأي حالة سابقة.

Revision ID: 0014_bank_ledger_link
Revises: 0013_expense_vendors
Create Date: 2026-08-18
"""
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0014_bank_ledger_link"
down_revision = "0013_expense_vendors"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    if not inspector.has_table("bank_accounts"):
        op.create_table(
            "bank_accounts",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(150), nullable=False),
            sa.Column("account_type", sa.String(20), nullable=False, server_default="BANK"),
            sa.Column("bank_name", sa.String(150), nullable=True),
            sa.Column("account_number", sa.String(50), nullable=True),
            sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
            sa.Column("notes", sa.String(255), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        )
        inspector = sa.inspect(conn)  # نعيد الفحص بعد الإنشاء عشان الخطوات التالية تشوف الجدول الجديد

    existing_columns = {c["name"] for c in inspector.get_columns("bank_accounts")}
    if "account_id" not in existing_columns:
        op.add_column(
            "bank_accounts",
            sa.Column("account_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=True),
        )
    if "balance" not in existing_columns:
        op.add_column(
            "bank_accounts",
            sa.Column("balance", sa.Numeric(14, 2), nullable=False, server_default="0"),
        )

    # حركات الحسابات البنكية/الخزائن (ref_type="bank_account") تُسجَّل بنفس جدول
    # cash_transactions (لإعادة استخدام كل منطق التقارير الموجود) لكن بدون صندوق فرع -
    # نُرخي القيد NOT NULL على cashbox_id عشان يسمح بهذا النوع الجديد من الحركات
    cash_tx_columns = {c["name"]: c for c in inspector.get_columns("cash_transactions")}
    if cash_tx_columns.get("cashbox_id", {}).get("nullable") is False:
        op.alter_column("cash_transactions", "cashbox_id", nullable=True)

    # حساب "معلّق" (Suspense Account) - طرف مقابل صحيح محاسبيًا لأي سند قبض/صرف عام
    # غير مرتبط بعميل/مورّد/مصروف محدَّد (ممارسة قياسية بأنظمة ERP) - يبقى ظاهرًا
    # بدليل الحسابات ليراجعه المحاسب دوريًا ويعيد تصنيفه للحساب الصحيح لاحقًا
    parent_11 = conn.execute(sa.text("SELECT id FROM accounts WHERE code = '11'")).scalar()
    exists = conn.execute(sa.text("SELECT 1 FROM accounts WHERE code = '11901'")).first()
    if parent_11 and not exists:
        conn.execute(
            sa.text(
                "INSERT INTO accounts (id, code, name, type, parent_id, is_postable) "
                "VALUES (:id, '11901', 'حساب معلّق - بانتظار المراجعة والتصنيف', 'ASSET', :parent_id, true)"
            ),
            {"id": str(uuid.uuid4()), "parent_id": parent_11},
        )


def downgrade() -> None:
    op.alter_column("cash_transactions", "cashbox_id", nullable=False)
    op.drop_column("bank_accounts", "balance")
    op.drop_column("bank_accounts", "account_id")

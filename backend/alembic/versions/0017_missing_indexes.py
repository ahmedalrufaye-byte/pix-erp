"""إضافة فهارس (Index) ناقصة على أعمدة تُستخدم بكثرة بالفلترة والـJOIN عبر كل النظام
(branch_id بشكل خاص - 17 جدولًا، مفلترة 35+ مرة بالـendpoints بدون أي فهرس) + مفاتيح
خارجية حرجة أخرى (employee_id، product_id، customer_id، supplier_id، account_id...)
وأهم أعمدة التاريخ المستخدَمة بالفلترة الزمنية. إضافية بحتة - صفر تغيير بالمنطق أو
البيانات، فقط تسريع الاستعلامات مع نمو البيانات. كل فهرس بـIF NOT EXISTS (آمن للتشغيل
بأي حالة سابقة ولا يفشل لو رجعنا لتشغيله مرتين بالغلط).

Revision ID: 0017_missing_indexes
Revises: 0016_je_cost_center
Create Date: 2026-08-19
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_missing_indexes"
down_revision = "0016_je_cost_center"
branch_labels = None
depends_on = None

# (اسم الجدول، اسم العمود) - نبنيها بصيغة IF NOT EXISTS مباشرة
INDEXES = [
    # branch_id - الأكثر أهمية (17 جدولًا، مفلترة بكل endpoint تقريبًا)
    ("journal_entries", "branch_id"),
    ("approval_requests", "branch_id"),
    ("audit_logs", "branch_id"),
    ("notifications", "branch_id"),
    ("bank_accounts", "branch_id"),
    ("cost_centers", "branch_id"),
    ("expenses", "branch_id"),
    ("recurring_expenses", "branch_id"),
    ("employees", "branch_id"),
    ("payroll_runs", "branch_id"),
    ("purchase_orders", "branch_id"),
    ("purchase_returns", "branch_id"),
    ("quotes", "branch_id"),
    ("invoices", "branch_id"),
    ("sales_returns", "branch_id"),
    ("supplier_payments", "branch_id"),
    ("users", "branch_id"),
    ("branch_transfers", "from_branch_id"),
    ("branch_transfers", "to_branch_id"),
    # مفاتيح خارجية حرجة (JOIN/فلترة متكررة)
    ("journal_entry_lines", "journal_entry_id"),
    ("journal_entry_lines", "account_id"),
    ("journal_entry_lines", "cost_center_id"),
    ("salary_history", "employee_id"),
    ("leave_requests", "employee_id"),
    ("employee_loans", "employee_id"),
    ("bonuses", "employee_id"),
    ("penalties", "employee_id"),
    ("allowances", "employee_id"),
    ("overtime_records", "employee_id"),
    ("attendance", "employee_id"),
    ("payroll_lines", "employee_id"),
    ("payroll_lines", "payroll_run_id"),
    ("stock_levels", "product_id"),
    ("stock_movements", "product_id"),
    ("purchase_order_items", "product_id"),
    ("purchase_orders", "supplier_id"),
    ("purchase_returns", "supplier_id"),
    ("quote_items", "product_id"),
    ("quotes", "customer_id"),
    ("invoices", "customer_id"),
    ("invoice_items", "product_id"),
    ("invoice_payments", "invoice_id"),
    ("sales_return_items", "product_id"),
    ("supplier_payments", "supplier_id"),
    ("branch_transfer_items", "product_id"),
    ("cash_transactions", "cashbox_id"),
    # أعمدة تاريخ مستخدَمة بالفلترة الزمنية بكثرة
    ("invoices", "issue_date"),
    ("purchase_orders", "order_date"),
    ("expenses", "expense_date"),
    ("journal_entries", "date"),
    ("cash_transactions", "created_at"),
    ("attendance", "date"),
]


def upgrade() -> None:
    conn = op.get_bind()
    for table, column in INDEXES:
        index_name = f"ix_{table}_{column}"
        conn.execute(
            sa.text(f'CREATE INDEX IF NOT EXISTS "{index_name}" ON "{table}" ("{column}")')
        )


def downgrade() -> None:
    conn = op.get_bind()
    for table, column in INDEXES:
        index_name = f"ix_{table}_{column}"
        conn.execute(sa.text(f'DROP INDEX IF EXISTS "{index_name}"'))
"""نظام الموظفين والرواتب الكامل: ملف موظف، سجل زيادات، حضور/انصراف، إجازات، سلف
وقروض، مكافآت، عقوبات، بدلات، عمل إضافي، مسير رواتب (بدورة اعتماد DRAFT→APPROVED→PAID
بنفس نمط المصروفات) مرتبط محاسبيًا (حساب "رواتب مستحقة الدفع" 21103 جديد). إضافية
بحتة، لا تمس أي جدول موجود. كل خطوة محمية بتحقق IF NOT EXISTS احتياطًا.

Revision ID: 0015_hr_payroll
Revises: 0014_bank_ledger_link
Create Date: 2026-08-19
"""
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0015_hr_payroll"
down_revision = "0014_bank_ledger_link"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    def has(table):
        return inspector.has_table(table)

    # حساب "رواتب مستحقة الدفع" - خصم جديد تحت "211" (نفس أب ذمم الموردين/ضريبة المبيعات الحاليين)
    parent_211 = conn.execute(sa.text("SELECT id FROM accounts WHERE code = '211'")).scalar()
    exists = conn.execute(sa.text("SELECT 1 FROM accounts WHERE code = '21103'")).first()
    if parent_211 and not exists:
        conn.execute(
            sa.text(
                "INSERT INTO accounts (id, code, name, type, parent_id, is_postable) "
                "VALUES (:id, '21103', 'رواتب مستحقة الدفع', 'LIABILITY', :parent_id, true)"
            ),
            {"id": str(uuid.uuid4()), "parent_id": parent_211},
        )

    if not has("employees"):
        op.create_table(
            "employees",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_number", sa.String(30), unique=True, nullable=False),
            sa.Column("full_name", sa.String(150), nullable=False),
            sa.Column("phone", sa.String(30), nullable=True),
            sa.Column("email", sa.String(150), nullable=True),
            sa.Column("nationality", sa.String(50), nullable=True),
            sa.Column("department", sa.String(100), nullable=True),
            sa.Column("position", sa.String(100), nullable=True),
            sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
            sa.Column("manager_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=True),
            sa.Column("hire_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("employment_type", sa.String(20), nullable=False, server_default="FULL_TIME"),
            sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
            sa.Column("basic_salary", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("hourly_rate", sa.Numeric(14, 2), nullable=True),
            sa.Column("daily_rate", sa.Numeric(14, 2), nullable=True),
            sa.Column("payment_method", sa.String(20), nullable=False, server_default="CASH"),
            sa.Column("bank_account_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("bank_accounts.id"), nullable=True),
            sa.Column("cost_center_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cost_centers.id"), nullable=True),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not has("salary_history"):
        op.create_table(
            "salary_history",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("change_date", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("previous_salary", sa.Numeric(14, 2), nullable=False),
            sa.Column("new_salary", sa.Numeric(14, 2), nullable=False),
            sa.Column("reason", sa.String(255), nullable=True),
            sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        )

    if not has("leave_types"):
        op.create_table(
            "leave_types",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(100), nullable=False),
            sa.Column("annual_days_default", sa.Numeric(6, 2), nullable=False, server_default="0"),
        )
        conn = op.get_bind()
        for name, days in [("إجازة سنوية", 30), ("إجازة مرضية", 14), ("إجازة بدون راتب", 0), ("إجازة طارئة", 5), ("إجازة رسمية", 0), ("إجازة خاصة", 0)]:
            conn.execute(
                sa.text("INSERT INTO leave_types (id, name, annual_days_default) VALUES (:id, :name, :days)"),
                {"id": str(uuid.uuid4()), "name": name, "days": days},
            )

    if not has("leave_requests"):
        op.create_table(
            "leave_requests",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("leave_type_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("leave_types.id"), nullable=False),
            sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("days_count", sa.Numeric(6, 2), nullable=False),
            sa.Column("reason", sa.String(500), nullable=True),
            sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
            sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not has("employee_loans"):
        op.create_table(
            "employee_loans",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False),
            sa.Column("issue_date", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("installments_count", sa.Integer(), nullable=False),
            sa.Column("installment_amount", sa.Numeric(14, 2), nullable=False),
            sa.Column("remaining_balance", sa.Numeric(14, 2), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
            sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        )

    if not has("bonuses"):
        op.create_table(
            "bonuses",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("type", sa.String(20), nullable=False, server_default="FIXED"),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False),
            sa.Column("reason", sa.String(255), nullable=True),
            sa.Column("payroll_month", sa.String(7), nullable=False),
            sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not has("penalties"):
        op.create_table(
            "penalties",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("type", sa.String(20), nullable=False, server_default="AMOUNT_DEDUCTION"),
            sa.Column("reason", sa.String(255), nullable=True),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("payroll_month", sa.String(7), nullable=False),
            sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not has("allowances"):
        op.create_table(
            "allowances",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("type", sa.String(20), nullable=False, server_default="OTHER"),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not has("overtime_records"):
        op.create_table(
            "overtime_records",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("date", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("hours", sa.Numeric(6, 2), nullable=False),
            sa.Column("rate_per_hour", sa.Numeric(14, 2), nullable=False),
            sa.Column("payroll_month", sa.String(7), nullable=False),
            sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        )

    if not has("attendance"):
        op.create_table(
            "attendance",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("date", sa.DateTime(timezone=True), nullable=False),
            sa.Column("check_in", sa.DateTime(timezone=True), nullable=True),
            sa.Column("check_out", sa.DateTime(timezone=True), nullable=True),
            sa.Column("status", sa.String(20), nullable=False, server_default="PRESENT"),
            sa.Column("late_minutes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not has("payroll_runs"):
        op.create_table(
            "payroll_runs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("month", sa.String(7), nullable=False),
            sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
            sa.Column("status", sa.String(20), nullable=False, server_default="DRAFT"),
            sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        )

    if not has("payroll_lines"):
        op.create_table(
            "payroll_lines",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("payroll_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("payroll_runs.id"), nullable=False),
            sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id"), nullable=False),
            sa.Column("basic_salary", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("total_allowances", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("total_overtime", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("total_bonuses", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("total_deductions", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("net_salary", sa.Numeric(14, 2), nullable=False, server_default="0"),
        )


def downgrade() -> None:
    op.drop_table("payroll_lines")
    op.drop_table("payroll_runs")
    op.drop_table("attendance")
    op.drop_table("overtime_records")
    op.drop_table("allowances")
    op.drop_table("penalties")
    op.drop_table("bonuses")
    op.drop_table("employee_loans")
    op.drop_table("leave_requests")
    op.drop_table("leave_types")
    op.drop_table("salary_history")
    op.drop_table("employees")

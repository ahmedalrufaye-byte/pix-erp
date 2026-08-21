"""إضافة عمود is_postable لدليل الحسابات - يميّز الحسابات الإجمالية (تجميعية للتقارير)
عن الحسابات الجزئية القابلة للترحيل فعليًا، متوافق مع هيكلية دليل الحسابات الموحد العراقي.

Revision ID: 0002_iraqi_coa_is_postable
Revises: 0001_initial_schema
Create Date: 2026-08-15
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_iraqi_coa_is_postable"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "accounts",
        sa.Column("is_postable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    # زيادة طول عمود الرمز احتياطًا (الترميز الهرمي الجديد ما زال ضمن 20 حرفًا، لكن نتيح هامشًا لمستويات أعمق مستقبلًا)
    op.alter_column("accounts", "code", type_=sa.String(30), existing_type=sa.String(20))


def downgrade() -> None:
    op.alter_column("accounts", "code", type_=sa.String(20), existing_type=sa.String(30))
    op.drop_column("accounts", "is_postable")

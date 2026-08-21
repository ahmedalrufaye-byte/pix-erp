"""توسيع وحدة المصروفات: تصنيف رئيسي/فرعي حقيقي (expense_categories، هرمي)، مراكز
تكلفة (cost_centers)، وحقول إضافية للمصروف (مورّد، رقم إيصال، طريقة دفع، مركز تكلفة،
حالة مسودة/معتمد) - إضافية بحتة، لا تمس أي بيانات موجودة. يزرع 14 فئة رئيسية وفروعها
(69 صف) مطابقة لمقترح المستخدم.

Revision ID: 0011_expense_categories
Revises: 0010_expenses
Create Date: 2026-08-18
"""
import uuid

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0011_expense_categories"
down_revision = "0010_expenses"
branch_labels = None
depends_on = None

# (id, name, account_code, parent_id_or_None)
SEED_ROWS = [
        ("76aeecff-a730-4657-8ae9-576300e1577b", "الإيجار", "32101", None),
        ("c0fbae96-5dfc-4843-b464-cc7f957693d4", "إيجار فرع", "32101", "76aeecff-a730-4657-8ae9-576300e1577b"),
        ("3a4dd59a-7ec1-4698-aa46-367aa87c7954", "إيجار مستودع", "32101", "76aeecff-a730-4657-8ae9-576300e1577b"),
        ("2e0e6008-3000-4a54-aee5-42a0d14a7c33", "إيجار مكتب", "32101", "76aeecff-a730-4657-8ae9-576300e1577b"),
        ("8cf99915-4ba7-46c6-bf1e-eefcc6b5ac90", "الوقود", "32106", None),
        ("e1e8e504-793f-47fa-a99d-520f7bf33f52", "وقود سيارات", "32106", "8cf99915-4ba7-46c6-bf1e-eefcc6b5ac90"),
        ("7c85b01e-1869-418a-9b70-0cd97dac8f97", "وقود شاحنات", "32106", "8cf99915-4ba7-46c6-bf1e-eefcc6b5ac90"),
        ("3e28aed7-d0f0-49a0-ade4-0c514bf92d23", "وقود مولدات", "32106", "8cf99915-4ba7-46c6-bf1e-eefcc6b5ac90"),
        ("ef1b3771-2d04-44a7-aeb5-fb24f7e2d784", "الطعام والضيافة", "32107", None),
        ("b05d2de7-db3c-4bf7-a704-a464f93f3e1a", "طعام موظفين", "32107", "ef1b3771-2d04-44a7-aeb5-fb24f7e2d784"),
        ("737cb964-8f2c-4efa-911d-23073df13238", "ضيافة", "32107", "ef1b3771-2d04-44a7-aeb5-fb24f7e2d784"),
        ("5f38ecc3-be3a-412f-abb5-c119dac868e7", "وجبات", "32107", "ef1b3771-2d04-44a7-aeb5-fb24f7e2d784"),
        ("63cfbdfd-41eb-45fe-8996-63d907a9696e", "الصيانة", "32104", None),
        ("c88a83e3-d8ca-4e13-83e5-08e854804a92", "صيانة سيارات", "32104", "63cfbdfd-41eb-45fe-8996-63d907a9696e"),
        ("ae34c1c5-ccee-4ee6-9b19-d6ecbb16a195", "صيانة معدات", "32104", "63cfbdfd-41eb-45fe-8996-63d907a9696e"),
        ("b9a5f2d3-79c1-4387-bd69-240a15f45ef8", "صيانة مباني", "32104", "63cfbdfd-41eb-45fe-8996-63d907a9696e"),
        ("320d7e40-8830-4ec5-8e6d-9064a863ea2a", "صيانة أجهزة", "32104", "63cfbdfd-41eb-45fe-8996-63d907a9696e"),
        ("3e81b342-5077-44b6-9dbc-a2c74f26d92f", "لوازم ومهمات", "32108", None),
        ("fe1e8a2a-4200-4598-8fcc-9f045cf80fc5", "أدوات", "32108", "3e81b342-5077-44b6-9dbc-a2c74f26d92f"),
        ("5e9ce8e0-8eba-4238-9eb0-00a5b3743efc", "مواد تشغيل", "32108", "3e81b342-5077-44b6-9dbc-a2c74f26d92f"),
        ("64d424f7-6732-4607-9d4f-9412de8a679e", "مستلزمات", "32108", "3e81b342-5077-44b6-9dbc-a2c74f26d92f"),
        ("3b609ece-a272-47be-9074-c214d68b1a74", "قرطاسية وطباعة", "32108", "3e81b342-5077-44b6-9dbc-a2c74f26d92f"),
        ("ebdf6d76-9244-42f1-8bfb-bb3df9cc57eb", "الرواتب", "32102", None),
        ("1a8bb64c-de83-470d-9ad0-aca828abd3e8", "رواتب الموظفين", "32102", "ebdf6d76-9244-42f1-8bfb-bb3df9cc57eb"),
        ("26abd2a9-19ed-4d52-8665-1984d8c2c062", "مكافآت", "32102", "ebdf6d76-9244-42f1-8bfb-bb3df9cc57eb"),
        ("a41a013a-c343-4cc6-85d8-063d15a77652", "بدلات", "32102", "ebdf6d76-9244-42f1-8bfb-bb3df9cc57eb"),
        ("3c497be8-3a43-4b1c-9548-904e80b271fd", "الأجور اليومية", "32109", None),
        ("a86182c2-0730-480c-89d4-3a92a64d1c2e", "أجور عمال", "32109", "3c497be8-3a43-4b1c-9548-904e80b271fd"),
        ("cd57f21f-25fa-4b81-b76d-d39bd05eb9e9", "تحميل وتنزيل", "32109", "3c497be8-3a43-4b1c-9548-904e80b271fd"),
        ("c99087df-cdb9-4998-b430-f90231b16c93", "عمال مؤقتون", "32109", "3c497be8-3a43-4b1c-9548-904e80b271fd"),
        ("d8086139-c84f-4f31-a30b-13aaf67f4cb6", "الكهرباء والماء", "32103", None),
        ("ad899377-a02e-4c60-b193-f312f72fe580", "كهرباء", "32103", "d8086139-c84f-4f31-a30b-13aaf67f4cb6"),
        ("f9d9f7e4-e22e-41be-ba66-8beceb2bb118", "ماء", "32103", "d8086139-c84f-4f31-a30b-13aaf67f4cb6"),
        ("33a285c9-9272-49fb-a8ca-3d92836ef424", "مولد", "32103", "d8086139-c84f-4f31-a30b-13aaf67f4cb6"),
        ("8a73aeba-c78a-4311-9abd-8d39a3ce67e9", "وقود مولدة", "32103", "d8086139-c84f-4f31-a30b-13aaf67f4cb6"),
        ("a4dacde3-9b72-4815-86ac-6a12e8ff8e26", "الاتصالات والإنترنت", "32110", None),
        ("6ceff23b-ff69-4a68-8d83-27240def6b50", "هاتف", "32110", "a4dacde3-9b72-4815-86ac-6a12e8ff8e26"),
        ("1ec16615-f326-4c8d-89e9-318a661f5dbf", "إنترنت", "32110", "a4dacde3-9b72-4815-86ac-6a12e8ff8e26"),
        ("9e1e7a48-1474-4f74-9fa1-d46a884feb2b", "خطوط", "32110", "a4dacde3-9b72-4815-86ac-6a12e8ff8e26"),
        ("ac4142ea-2855-4254-bf76-70d7ebd54ee5", "النقل والمواصلات", "32111", None),
        ("b0a71d89-4bda-4577-8604-6eeb1d7d57d2", "نقل", "32111", "ac4142ea-2855-4254-bf76-70d7ebd54ee5"),
        ("aa45493f-3f8f-4ca1-bdab-fb5f956d2d60", "أجور شحن", "32111", "ac4142ea-2855-4254-bf76-70d7ebd54ee5"),
        ("50739e7f-26b6-413a-85ac-902ffef131ac", "أجور سيارات", "32111", "ac4142ea-2855-4254-bf76-70d7ebd54ee5"),
        ("cf98f6ac-58f8-4c40-aed3-0f6b043da193", "التسويق والإعلان", "32113", None),
        ("e751f453-40a8-4560-84d9-6df188c7cde2", "إعلانات", "32113", "cf98f6ac-58f8-4c40-aed3-0f6b043da193"),
        ("9954b476-4f3d-41cc-a455-503fd6306c7e", "مطبوعات دعائية", "32113", "cf98f6ac-58f8-4c40-aed3-0f6b043da193"),
        ("ed39a716-8784-4c8d-9b29-ed0f92b7334d", "عروض ترويجية", "32113", "cf98f6ac-58f8-4c40-aed3-0f6b043da193"),
        ("1c32b972-d7a5-4e1f-b4ec-66467d41a87f", "التقنية والبرمجيات", "32114", None),
        ("f9d9bf69-6798-4017-a919-069d25f917b7", "برامج", "32114", "1c32b972-d7a5-4e1f-b4ec-66467d41a87f"),
        ("b9d35962-a5ed-4ba1-8bcd-654ca75c423e", "اشتراكات", "32114", "1c32b972-d7a5-4e1f-b4ec-66467d41a87f"),
        ("dd71efc4-f0d8-4bf0-9ead-2c41dafc5d80", "استضافة", "32114", "1c32b972-d7a5-4e1f-b4ec-66467d41a87f"),
        ("1b77cd7b-f4fe-49cc-84fa-df2b2073755a", "البنوك والتمويل", "32115", None),
        ("43ff62e9-29ce-4090-b112-b95ab5dab85a", "عمولات مصرفية", "32115", "1b77cd7b-f4fe-49cc-84fa-df2b2073755a"),
        ("08c716a8-9d99-4dbf-8e00-7aeccdf92d4c", "فوائد", "32115", "1b77cd7b-f4fe-49cc-84fa-df2b2073755a"),
        ("4bc5abb7-782e-487e-a646-f80ad50f4ed4", "رسوم تحويل", "32115", "1b77cd7b-f4fe-49cc-84fa-df2b2073755a"),
        ("db233fb3-f123-4800-99f5-395a4794af43", "الخدمات المهنية", "32116", None),
        ("2362c693-3efe-4939-8750-173be407ae4f", "محاسب", "32116", "db233fb3-f123-4800-99f5-395a4794af43"),
        ("a89c9ca8-055c-43a9-a166-59a79dbd5531", "محامي", "32116", "db233fb3-f123-4800-99f5-395a4794af43"),
        ("95f2f5ee-3f03-4bf6-b578-b84d9be5e3fd", "استشارات", "32116", "db233fb3-f123-4800-99f5-395a4794af43"),
        ("04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca", "مصروفات أخرى", "32112", None),
        ("f238f252-07db-4d66-b50f-b11a75727e0f", "تأمين", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("36a1526c-2a85-4848-bc7d-142616093f9d", "ضرائب ورسوم حكومية", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("84e017ab-6f10-48ba-827f-0c23a7594dc5", "سفر وإقامة", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("46e0212f-bf63-4ca0-81ab-6a9a515d26e0", "تدريب وتطوير", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("a354c035-69bb-498c-be20-8fcfec7c5066", "بريد وشحن", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("015f93e5-cc90-420c-9560-e2ccd2b56649", "نظافة", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("70a82403-e95e-4fb1-9f27-92c3d3b12027", "أمن وحراسة", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("f6d8f3cc-3da4-4fd4-91e6-8ed1ab494bcd", "ملابس ومعدات سلامة", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
        ("35a6f9ff-c4d0-4b96-97bb-ccc749eaccd9", "رسوم تراخيص وتجديد", "32112", "04ffc3dc-38f6-45ff-8f6b-418c6e87c0ca"),
]


def upgrade() -> None:
    op.create_table(
        "expense_categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("account_code", sa.String(20), nullable=False),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("expense_categories.id"), nullable=True),
    )
    op.create_table(
        "cost_centers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=True),
    )

    conn = op.get_bind()
    for row_id, name, account_code, parent_id in SEED_ROWS:
        conn.execute(
            sa.text(
                "INSERT INTO expense_categories (id, name, account_code, parent_id) "
                "VALUES (:id, :name, :account_code, :parent_id)"
            ),
            {"id": row_id, "name": name, "account_code": account_code, "parent_id": parent_id},
        )

    op.add_column("expenses", sa.Column("category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("expense_categories.id"), nullable=True))
    op.add_column("expenses", sa.Column("supplier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("suppliers.id"), nullable=True))
    op.add_column("expenses", sa.Column("cost_center_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cost_centers.id"), nullable=True))
    op.add_column("expenses", sa.Column("receipt_number", sa.String(50), nullable=True))
    op.add_column("expenses", sa.Column("payment_method", sa.String(20), nullable=False, server_default="CASH"))
    op.add_column("expenses", sa.Column("status", sa.String(20), nullable=False, server_default="APPROVED"))
    op.add_column("expenses", sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True))
    op.add_column("expenses", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "recurring_expenses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("expense_categories.id"), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("frequency_label", sa.String(50), nullable=False, server_default="شهري"),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("recurring_expenses")
    op.drop_column("expenses", "approved_at")
    op.drop_column("expenses", "approved_by_id")
    op.drop_column("expenses", "status")
    op.drop_column("expenses", "payment_method")
    op.drop_column("expenses", "receipt_number")
    op.drop_column("expenses", "cost_center_id")
    op.drop_column("expenses", "supplier_id")
    op.drop_column("expenses", "category_id")
    op.drop_table("cost_centers")
    op.drop_table("expense_categories")
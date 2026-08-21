"""
سكربت زرع البيانات الأولية (Seed).
التشغيل: من داخل مجلد backend بعد تفعيل البيئة الافتراضية:
    python -m scripts.seed
"""
from decimal import Decimal

from app.database import SessionLocal
from app.models.role import Role, RoleName, Permission
from app.models.branch import Branch, Warehouse
from app.models.user import User
from app.models.product import Category, Unit
from app.models.supplier import Supplier
from app.models.accounting import Account, AccountType
from app.models.cashbox import Cashbox
from app.core.security import hash_password

ROLE_LABELS_AR = {
    RoleName.SUPER_ADMIN: "مدير النظام",
    RoleName.GENERAL_MANAGER: "المدير العام",
    RoleName.ACCOUNTANT: "محاسب",
    RoleName.BRANCH_MANAGER: "مدير فرع",
    RoleName.SALES_EMPLOYEE: "موظف مبيعات",
    RoleName.WAREHOUSE_EMPLOYEE: "أمين مخزن",
}

# دليل الحسابات - الترميز الموحد العراقي (تدرّج هرمي 5 مستويات):
#   1 قسم رئيسي → 11 مجموعة → 111 نوع → 1110 حساب عام → 11101 حساب جزئي (قابل للترحيل فعليًا)
# كل عنصر: (الرمز، الاسم، النوع، رمز الأب أو None، قابل للترحيل؟)
# الحسابات غير القابلة للترحيل (is_postable=False) للعرض والتجميع بالتقارير فقط - لا تُسجَّل عليها قيود مباشرة.
CHART_OF_ACCOUNTS = [
    # 1 - الموجودات
    ("1", "الموجودات", AccountType.ASSET, None, False),
    ("11", "الموجودات المتداولة", AccountType.ASSET, "1", False),
    ("111", "النقدية وما يعادلها", AccountType.ASSET, "11", False),
    ("1110", "حسابات نقدية عامة", AccountType.ASSET, "111", False),
    ("11101", "الصندوق", AccountType.ASSET, "1110", True),
    ("11102", "البنك", AccountType.ASSET, "1110", True),
    ("112", "الذمم المدينة", AccountType.ASSET, "11", False),
    ("1120", "ذمم عملاء عامة", AccountType.ASSET, "112", False),
    ("11201", "ذمم العملاء", AccountType.ASSET, "1120", True),
    ("113", "المخزون", AccountType.ASSET, "11", False),
    ("1130", "حسابات مخزون عامة", AccountType.ASSET, "113", False),
    ("11301", "مخزون البضاعة", AccountType.ASSET, "1130", True),
    ("11901", "حساب معلّق - بانتظار المراجعة والتصنيف", AccountType.ASSET, "11", True),

    # 2 - المطلوبات وحقوق الملكية
    ("2", "المطلوبات وحقوق الملكية", AccountType.LIABILITY, None, False),
    ("21", "المطلوبات المتداولة", AccountType.LIABILITY, "2", False),
    ("211", "الذمم الدائنة", AccountType.LIABILITY, "21", False),
    ("2110", "ذمم موردين عامة", AccountType.LIABILITY, "211", False),
    ("21101", "ذمم الموردين", AccountType.LIABILITY, "2110", True),
    ("21102", "ضريبة مبيعات مستحقة", AccountType.LIABILITY, "211", True),
    ("21103", "رواتب مستحقة الدفع", AccountType.LIABILITY, "211", True),
    ("22", "حقوق الملكية", AccountType.EQUITY, "2", False),
    ("221", "رأس المال", AccountType.EQUITY, "22", False),
    ("2210", "حسابات رأس مال عامة", AccountType.EQUITY, "221", False),
    ("22101", "رأس المال", AccountType.EQUITY, "2210", True),

    # 3 - الاستخدامات (تكاليف ومصروفات)
    ("3", "الاستخدامات", AccountType.EXPENSE, None, False),
    ("31", "تكلفة المبيعات", AccountType.EXPENSE, "3", False),
    ("311", "تكلفة البضاعة المباعة", AccountType.EXPENSE, "31", False),
    ("3110", "حسابات تكلفة عامة", AccountType.EXPENSE, "311", False),
    ("31101", "تكلفة البضاعة المباعة", AccountType.EXPENSE, "3110", True),
    ("32", "المصروفات التشغيلية", AccountType.EXPENSE, "3", False),
    ("321", "مصروفات عمومية وإدارية", AccountType.EXPENSE, "32", False),
    ("32101", "إيجار", AccountType.EXPENSE, "321", True),
    ("32102", "رواتب", AccountType.EXPENSE, "321", True),
    ("32103", "كهرباء", AccountType.EXPENSE, "321", True),
    ("32104", "صيانة", AccountType.EXPENSE, "321", True),
    ("32105", "قرطاسية", AccountType.EXPENSE, "321", True),
    ("32113", "تسويق وإعلان", AccountType.EXPENSE, "321", True),
    ("32114", "تقنية وبرمجيات", AccountType.EXPENSE, "321", True),
    ("32116", "خدمات مهنية", AccountType.EXPENSE, "321", True),

    # 4 - الموارد (الإيرادات)
    ("4", "الموارد", AccountType.REVENUE, None, False),
    ("41", "إيرادات المبيعات", AccountType.REVENUE, "4", False),
    ("411", "إيرادات مبيعات البضاعة", AccountType.REVENUE, "41", False),
    ("4110", "حسابات مبيعات عامة", AccountType.REVENUE, "411", False),
    ("41101", "مبيعات البضاعة", AccountType.REVENUE, "4110", True),
]

# الصلاحيات الدقيقة - كل صلاحية مربوطة بالأدوار التي تملكها
PERMISSIONS = {
    "sales.create": "إنشاء فاتورة بيع",
    "inventory.create": "تسجيل حركة مخزون يدوية",
    "inventory.adjust": "اعتماد جرد وتسويات",
    "inventory.transfer": "إنشاء/شحن/استلام تحويل بين فروع",
    "purchases.create": "إنشاء أمر شراء/مرتجع شراء",
    "purchases.receive": "استلام أمر شراء",
    "cashbox.create": "تسجيل حركة صندوق",
    "reports.view_profit": "الاطلاع على تقارير الأرباح والخسائر",
}

ROLE_PERMISSIONS = {
    RoleName.SUPER_ADMIN: list(PERMISSIONS.keys()),
    RoleName.GENERAL_MANAGER: list(PERMISSIONS.keys()),
    RoleName.ACCOUNTANT: ["purchases.create", "purchases.receive", "cashbox.create", "reports.view_profit"],
    RoleName.BRANCH_MANAGER: ["sales.create", "inventory.create", "inventory.adjust", "inventory.transfer", "purchases.create", "purchases.receive", "cashbox.create"],
    RoleName.SALES_EMPLOYEE: ["sales.create"],
    RoleName.WAREHOUSE_EMPLOYEE: ["inventory.create", "inventory.adjust", "inventory.transfer", "purchases.receive"],
}

SAMPLE_SUPPLIERS = [
    {"name": "شركة دنتال وورلد للتوريدات الطبية", "phone": "07801112233", "email": "sales@dentalworld-example.com"},
    {"name": "مؤسسة الرافدين لمستلزمات التجميل", "phone": "07709998877", "email": None},
]


def run():
    db = SessionLocal()
    try:
        # 1) الأدوار
        for role_name, label in ROLE_LABELS_AR.items():
            if not db.query(Role).filter(Role.name == role_name).first():
                db.add(Role(name=role_name, label_ar=label))
        db.commit()

        # 1.ب) الصلاحيات الدقيقة + ربطها بالأدوار
        for code, description in PERMISSIONS.items():
            if not db.query(Permission).filter(Permission.code == code).first():
                db.add(Permission(code=code, description=description))
        db.commit()

        for role_name, perm_codes in ROLE_PERMISSIONS.items():
            role = db.query(Role).filter(Role.name == role_name).first()
            for code in perm_codes:
                perm = db.query(Permission).filter(Permission.code == code).first()
                if perm and perm not in role.permissions:
                    role.permissions.append(perm)
        db.commit()
        print("تم زرع الأدوار والصلاحيات الدقيقة وربطها.")

        # 2) المقر الرئيسي + مخزنه الافتراضي + صندوقه
        hq = db.query(Branch).filter(Branch.code == "HQ").first()
        if not hq:
            hq = Branch(name="المقر الرئيسي - بغداد", code="HQ", governorate="بغداد", is_headquarters=True)
            db.add(hq)
            db.flush()
            db.add(Warehouse(branch_id=hq.id, name="مخزن المقر الرئيسي", is_default=True))
            db.add(Cashbox(branch_id=hq.id, balance=Decimal("0")))
            db.commit()

        # 2.ب) الفروع الأربعة الإضافية (المطلوب: 5 فروع بما فيها المقر الرئيسي)
        extra_branches = [
            {"name": "فرع البصرة", "code": "BSR", "governorate": "البصرة"},
            {"name": "فرع أربيل", "code": "ERB", "governorate": "أربيل"},
            {"name": "فرع النجف", "code": "NJF", "governorate": "النجف"},
            {"name": "فرع الموصل", "code": "MSL", "governorate": "نينوى"},
        ]
        for b in extra_branches:
            existing = db.query(Branch).filter(Branch.code == b["code"]).first()
            if not existing:
                branch = Branch(name=b["name"], code=b["code"], governorate=b["governorate"], is_headquarters=False)
                db.add(branch)
                db.flush()
                db.add(Warehouse(branch_id=branch.id, name=f"مخزن {b['name']}", is_default=True))
                db.add(Cashbox(branch_id=branch.id, balance=Decimal("0")))
        db.commit()

        # 2.ج) صناديق للفروع التي أُنشئت في نسخة سابقة من seed.py بدون صندوق
        for branch in db.query(Branch).all():
            if not db.query(Cashbox).filter(Cashbox.branch_id == branch.id).first():
                db.add(Cashbox(branch_id=branch.id, balance=Decimal("0")))
        db.commit()

        # 3) مستخدم Admin تجريبي
        admin_email = "admin@company.iq"
        if not db.query(User).filter(User.email == admin_email).first():
            super_admin_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN).first()
            admin = User(
                full_name="مدير النظام",
                email=admin_email,
                phone="07700000000",
                password_hash=hash_password("Admin@123"),
                role_id=super_admin_role.id,
                branch_id=hq.id,
            )
            db.add(admin)
            db.commit()
            print("تم إنشاء مستخدم Admin تجريبي:")
            print("  البريد: admin@company.iq")
            print("  كلمة المرور: Admin@123")
        else:
            print("مستخدم Admin موجود مسبقًا.")

        all_branches = db.query(Branch).all()
        print(f"\nإجمالي الفروع المزروعة: {len(all_branches)}")
        for b in all_branches:
            print(f"  - {b.name} ({b.code})")

        # 4) الوحدات الأساسية
        default_units = ["قطعة", "علبة", "كرتون", "زجاجة", "أنبوب", "طقم", "كغم"]
        for u in default_units:
            if not db.query(Unit).filter(Unit.name == u).first():
                db.add(Unit(name=u))
        db.commit()

        # 5) تصنيفات المنتجات - مطابقة لنشاط الشركة الفعلي:
        #    أدوات وأجهزة عيادات طب الأسنان + مستحضرات تجميل وشامبو
        category_tree = {
            "أدوات وأجهزة عيادات الأسنان": [
                "أدوات فحص وتشخيص",
                "أدوات الحشو والترميم",
                "أدوات الجراحة والخلع",
                "أجهزة التعقيم",
                "أجهزة الأشعة",
                "مواد طبية استهلاكية (أسنان)",
                "كراسي ومعدات العيادة",
            ],
            "مستحضرات التجميل والعناية": [
                "شامبو ومستحضرات الشعر",
                "مستحضرات العناية بالبشرة",
                "أدوات ومعدات تجميل",
            ],
        }
        for parent_name, children in category_tree.items():
            parent = db.query(Category).filter(Category.name == parent_name).first()
            if not parent:
                parent = Category(name=parent_name)
                db.add(parent)
                db.flush()
            for child_name in children:
                if not db.query(Category).filter(Category.name == child_name, Category.parent_id == parent.id).first():
                    db.add(Category(name=child_name, parent_id=parent.id))
        db.commit()
        print("تم زرع التصنيفات والوحدات الافتراضية.")

        # 6) دليل الحسابات - الترميز الموحد العراقي (تدرّج هرمي) - إلزامي لعمل أي فاتورة أو قيد محاسبي
        # الزرع يمر بالقائمة بترتيبها المُعرَّف أعلاه (الآباء قبل الأبناء دائمًا بحكم بنية CHART_OF_ACCOUNTS)
        # ونربط parent_id عبر قاموس {code: account_row} نبنيه تدريجيًا.
        code_to_account = {}
        for code, name, acc_type, parent_code, is_postable in CHART_OF_ACCOUNTS:
            existing = db.query(Account).filter(Account.code == code).first()
            if existing:
                code_to_account[code] = existing
                continue
            parent = code_to_account.get(parent_code) if parent_code else None
            account = Account(
                code=code,
                name=name,
                type=acc_type,
                parent_id=parent.id if parent else None,
                is_postable=is_postable,
            )
            db.add(account)
            db.flush()  # لضمان توفر account.id فورًا لأي ابن يعتمد عليه بنفس الحلقة
            code_to_account[code] = account
        db.commit()
        print(f"تم زرع دليل الحسابات بالترميز الموحد العراقي ({len(CHART_OF_ACCOUNTS)} حساب).")

        # 7) موردون تجريبيون
        for s in SAMPLE_SUPPLIERS:
            if not db.query(Supplier).filter(Supplier.name == s["name"]).first():
                db.add(Supplier(name=s["name"], phone=s["phone"], email=s["email"], balance=Decimal("0")))
        db.commit()
        print("تم زرع الموردين التجريبيين.")

    finally:
        db.close()


if __name__ == "__main__":
    run()
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.accounting import Account, AccountType, JournalEntry, JournalEntryLine
from app.services import account_codes as AC


def _balance(db: Session, account: Account, branch_id: str | None, date_from=None, date_to=None) -> Decimal:
    """رصيد الحساب (مدين - دائن للأصول/المصروفات، والعكس لبقية الأنواع)، مفلتر اختياريًا بفرع وفترة"""
    query = db.query(JournalEntryLine).join(JournalEntry).filter(JournalEntryLine.account_id == account.id)
    if branch_id:
        query = query.filter(JournalEntry.branch_id == branch_id)
    if date_from:
        query = query.filter(JournalEntry.date >= date_from)
    if date_to:
        query = query.filter(JournalEntry.date <= date_to)
    total_debit = sum((l.debit for l in query), Decimal("0"))
    total_credit = sum((l.credit for l in query), Decimal("0"))
    if account.type in (AccountType.ASSET, AccountType.EXPENSE):
        return total_debit - total_credit
    return total_credit - total_debit


def trial_balance(db: Session, branch_id: str | None, date_from=None, date_to=None) -> dict:
    """
    ميزان المراجعة: كل حساب برصيده الافتتاحي (قبل date_from) وحركة الفترة (بين
    date_from وdate_to) والرصيد الختامي، موزّعًا على عمودي مدين/دائن حسب طبيعة
    الحساب - مع التحقق من أن إجمالي المدين = إجمالي الدائن (المبدأ المحاسبي الأساسي).
    date_from/date_to اختياريان تمامًا - بدونهما يبقى نفس السلوك القديم (كل الحركة
    من بداية النظام حتى الآن، بدون فصل افتتاحي/فترة).
    """
    accounts = db.query(Account).order_by(Account.code).all()
    rows = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")

    for a in accounts:
        opening_query = db.query(JournalEntryLine).join(JournalEntry).filter(JournalEntryLine.account_id == a.id)
        period_query = db.query(JournalEntryLine).join(JournalEntry).filter(JournalEntryLine.account_id == a.id)
        if branch_id:
            opening_query = opening_query.filter(JournalEntry.branch_id == branch_id)
            period_query = period_query.filter(JournalEntry.branch_id == branch_id)
        if date_from:
            opening_query = opening_query.filter(JournalEntry.date < date_from)
            period_query = period_query.filter(JournalEntry.date >= date_from)
        else:
            # بدون تاريخ بداية محدَّد، ما فيه "افتتاحي" منفصل - كل الحركة تُحسب ضمن الفترة
            opening_query = opening_query.filter(False)
        if date_to:
            period_query = period_query.filter(JournalEntry.date <= date_to)

        opening_debit = sum((l.debit for l in opening_query), Decimal("0"))
        opening_credit = sum((l.credit for l in opening_query), Decimal("0"))
        period_debit = sum((l.debit for l in period_query), Decimal("0"))
        period_credit = sum((l.credit for l in period_query), Decimal("0"))

        is_debit_nature = a.type in (AccountType.ASSET, AccountType.EXPENSE)
        net = (opening_debit + period_debit) - (opening_credit + period_credit) if is_debit_nature else (opening_credit + period_credit) - (opening_debit + period_debit)
        if net == 0 and opening_debit == 0 and opening_credit == 0 and period_debit == 0 and period_credit == 0:
            continue

        closing_debit = net if is_debit_nature and net > 0 else (abs(net) if not is_debit_nature and net < 0 else Decimal("0"))
        closing_credit = net if not is_debit_nature and net > 0 else (abs(net) if is_debit_nature and net < 0 else Decimal("0"))
        total_debit += closing_debit
        total_credit += closing_credit

        rows.append({
            "id": a.id,
            "code": a.code,
            "name": a.name,
            "opening_debit": opening_debit,
            "opening_credit": opening_credit,
            "period_debit": period_debit,
            "period_credit": period_credit,
            "debit": closing_debit,
            "credit": closing_credit,
        })

    return {
        "rows": rows,
        "total_debit": total_debit,
        "total_credit": total_credit,
        "is_balanced": total_debit == total_credit,
    }


def income_statement(db: Session, branch_id: str | None, date_from=None, date_to=None) -> dict:
    """
    قائمة الدخل (الأرباح والخسائر) لفترة محدَّدة: الإيرادات - المصروفات = صافي الربح.
    يتبع الترتيب المتعارف عليه: الإيرادات أولًا، ثم تكلفة البضاعة المباعة، ثم المصروفات
    التشغيلية. date_from/date_to اختياريان - بدونهما تُحسب كل الحركة من بداية النظام.
    """
    accounts = db.query(Account).order_by(Account.code).all()

    revenues = []
    cogs = []
    expenses = []
    total_revenue = Decimal("0")
    total_cogs = Decimal("0")
    total_expenses = Decimal("0")

    for a in accounts:
        bal = _balance(db, a, branch_id, date_from, date_to)
        if bal == 0:
            continue
        if a.type == AccountType.REVENUE:
            revenues.append({"code": a.code, "name": a.name, "amount": bal})
            total_revenue += bal
        elif a.type == AccountType.EXPENSE:
            if a.code == AC.COGS:  # تكلفة البضاعة المباعة تُعرض منفصلة عن المصروفات التشغيلية
                cogs.append({"code": a.code, "name": a.name, "amount": bal})
                total_cogs += bal
            else:
                expenses.append({"code": a.code, "name": a.name, "amount": bal})
                total_expenses += bal

    gross_profit = total_revenue - total_cogs
    net_profit = gross_profit - total_expenses

    return {
        "revenues": revenues,
        "total_revenue": total_revenue,
        "cogs": cogs,
        "total_cogs": total_cogs,
        "gross_profit": gross_profit,
        "expenses": expenses,
        "total_expenses": total_expenses,
        "net_profit": net_profit,
    }


def balance_sheet(db: Session, branch_id: str | None, date_to=None) -> dict:
    """
    الميزانية العمومية كما بتاريخ محدَّد (date_to): الأصول = الخصوم + حقوق الملكية.
    لقطة تراكمية (بدون تاريخ بداية - كل الحركة من الأول وحتى date_to). صافي ربح
    الفترة (من قائمة الدخل لنفس المدى) يُضاف لحقوق الملكية لضمان توازن الميزانية.
    """
    accounts = db.query(Account).order_by(Account.code).all()

    assets, liabilities, equity = [], [], []
    total_assets = total_liabilities = total_equity = Decimal("0")

    for a in accounts:
        bal = _balance(db, a, branch_id, date_to=date_to)
        if bal == 0:
            continue
        if a.type == AccountType.ASSET:
            assets.append({"code": a.code, "name": a.name, "amount": bal})
            total_assets += bal
        elif a.type == AccountType.LIABILITY:
            liabilities.append({"code": a.code, "name": a.name, "amount": bal})
            total_liabilities += bal
        elif a.type == AccountType.EQUITY:
            equity.append({"code": a.code, "name": a.name, "amount": bal})
            total_equity += bal

    net_profit = income_statement(db, branch_id, date_to=date_to)["net_profit"]
    if net_profit != 0:
        equity.append({"code": "-", "name": "أرباح الفترة (غير موزّعة)", "amount": net_profit})
        total_equity += net_profit

    return {
        "assets": assets,
        "total_assets": total_assets,
        "liabilities": liabilities,
        "total_liabilities": total_liabilities,
        "equity": equity,
        "total_equity": total_equity,
        "is_balanced": total_assets == (total_liabilities + total_equity),
    }


def general_ledger(db: Session, account_id, branch_id: str | None, date_from=None, date_to=None) -> dict:
    """
    دفتر الأستاذ لحساب واحد محدَّد: الرصيد السابق (كل الحركة قبل date_from) ثم كل
    سطر حركة بالترتيب الزمني ضمن الفترة برصيد جارٍ (Running Balance) بعده مباشرة -
    نفس مبدأ balance_before/balance_after المستخدم أصلاً بحركات الصندوق. يتيح فتح
    القيد الأصلي الكامل من أي سطر عبر journal_entry_id المرفَق بكل سطر.
    """
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        return None
    is_debit_nature = account.type in (AccountType.ASSET, AccountType.EXPENSE)

    opening_query = db.query(JournalEntryLine).join(JournalEntry).filter(JournalEntryLine.account_id == account_id)
    if branch_id:
        opening_query = opening_query.filter(JournalEntry.branch_id == branch_id)
    if date_from:
        opening_query = opening_query.filter(JournalEntry.date < date_from)
    else:
        opening_query = opening_query.filter(False)  # بدون تاريخ بداية، ما فيه "سابق" منفصل

    opening_debit = sum((l.debit for l in opening_query), Decimal("0"))
    opening_credit = sum((l.credit for l in opening_query), Decimal("0"))
    opening_balance = (opening_debit - opening_credit) if is_debit_nature else (opening_credit - opening_debit)

    period_query = db.query(JournalEntryLine).join(JournalEntry).filter(JournalEntryLine.account_id == account_id)
    if branch_id:
        period_query = period_query.filter(JournalEntry.branch_id == branch_id)
    if date_from:
        period_query = period_query.filter(JournalEntry.date >= date_from)
    if date_to:
        period_query = period_query.filter(JournalEntry.date <= date_to)
    period_lines = period_query.order_by(JournalEntry.date, JournalEntryLine.id).all()

    running = opening_balance
    rows = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")
    for l in period_lines:
        delta = (l.debit - l.credit) if is_debit_nature else (l.credit - l.debit)
        running += delta
        total_debit += l.debit
        total_credit += l.credit
        rows.append({
            "journal_entry_id": l.journal_entry_id,
            "date": l.journal_entry.date,
            "memo": l.journal_entry.memo,
            "ref_type": l.journal_entry.ref_type,
            "debit": l.debit,
            "credit": l.credit,
            "running_balance": running,
        })

    return {
        "account_code": account.code,
        "account_name": account.name,
        "opening_balance": opening_balance,
        "rows": rows,
        "total_debit": total_debit,
        "total_credit": total_credit,
        "closing_balance": running,
    }


def ar_aging(db: Session, branch_id: str | None) -> dict:
    """
    تقرير أعمار ديون العملاء (AR Aging): كل فاتورة غير مسدَّدة بالكامل (UNPAID أو
    PARTIALLY_PAID) موزَّعة حسب عمرها بالأيام (0-30 / 31-60 / 61-90 / أكثر من 90)
    اعتمادًا على تاريخ إصدارها - دقيق 100% لأن كل فاتورة تحمل paid_amount خاصًا بها.
    """
    from app.models.sales import Invoice
    from datetime import datetime, timezone

    query = db.query(Invoice).filter(Invoice.status.in_(["UNPAID", "PARTIALLY_PAID"]))
    if branch_id:
        query = query.filter(Invoice.branch_id == branch_id)
    invoices = query.all()

    now = datetime.now(timezone.utc)
    buckets = {"0-30": Decimal("0"), "31-60": Decimal("0"), "61-90": Decimal("0"), "90+": Decimal("0")}
    rows = []
    for inv in invoices:
        remaining = inv.total - inv.paid_amount
        if remaining <= 0:
            continue
        age_days = (now - inv.issue_date).days
        bucket = "0-30" if age_days <= 30 else "31-60" if age_days <= 60 else "61-90" if age_days <= 90 else "90+"
        buckets[bucket] += remaining
        rows.append({
            "customer_id": inv.customer_id,
            "invoice_number": inv.number,
            "issue_date": inv.issue_date,
            "age_days": age_days,
            "bucket": bucket,
            "remaining": remaining,
        })

    return {"rows": rows, "buckets": buckets, "total": sum(buckets.values(), Decimal("0"))}


def ap_aging(db: Session, branch_id: str | None) -> dict:
    """
    تقرير أعمار ذمم الموردين (AP Aging) - تقريبي وليس دقيقًا 100%: عكس الفواتير،
    أوامر الشراء لا تحمل paid_amount خاصًا بها (الدفعات تُخصَم من رصيد المورّد الكلي
    مباشرة بدون ربطها بأمر شراء محدَّد) - فلا يمكن معرفة أي أمر شراء بالضبط سُدِّد
    وأيها لا. كحل عملي: نعرض كل أوامر الشراء المستلَمة (RECEIVED) لكل مورّد له رصيد
    مستحق حاليًا، موزَّعة حسب تاريخ الاستلام، مع ملاحظة أن الإجمالي مطابق لرصيد
    المورّد الفعلي حتى لو توزيع البنود بين الأعمار تقريبي.
    """
    from app.models.purchase import PurchaseOrder
    from app.models.supplier import Supplier
    from datetime import datetime, timezone

    supplier_query = db.query(Supplier).filter(Supplier.balance > 0)
    suppliers = supplier_query.all()
    supplier_ids = {s.id for s in suppliers}
    supplier_balance_by_id = {s.id: s.balance for s in suppliers}

    now = datetime.now(timezone.utc)
    buckets = {"0-30": Decimal("0"), "31-60": Decimal("0"), "61-90": Decimal("0"), "90+": Decimal("0")}
    rows = []
    if supplier_ids:
        po_query = db.query(PurchaseOrder).filter(PurchaseOrder.status == "RECEIVED", PurchaseOrder.supplier_id.in_(supplier_ids))
        if branch_id:
            po_query = po_query.filter(PurchaseOrder.branch_id == branch_id)
        for po in po_query.all():
            age_days = (now - po.order_date).days
            bucket = "0-30" if age_days <= 30 else "31-60" if age_days <= 60 else "61-90" if age_days <= 90 else "90+"
            buckets[bucket] += po.total
            rows.append({
                "supplier_id": po.supplier_id,
                "po_number": po.number,
                "order_date": po.order_date,
                "age_days": age_days,
                "bucket": bucket,
                "amount": po.total,
            })

    return {
        "rows": rows,
        "buckets": buckets,
        "total_from_orders": sum(buckets.values(), Decimal("0")),
        "total_actual_balance": sum(supplier_balance_by_id.values(), Decimal("0")),
        "is_approximate": True,
    }

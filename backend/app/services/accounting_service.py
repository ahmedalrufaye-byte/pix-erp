from decimal import Decimal
from datetime import datetime

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.accounting import JournalEntry, JournalEntryLine, Account, AccountingPeriod


def create_journal_entry(
    db: Session,
    *,
    memo: str,
    lines: list[dict],  # [{"account_code": "11101", "debit": Decimal, "credit": Decimal, "cost_center_id": uuid|None}, ...]
    ref_type: str | None = None,
    ref_id=None,
    branch_id=None,
    created_by_id=None,
    entry_date: datetime | None = None,
    allow_closed_period: bool = False,
) -> JournalEntry:
    """
    ينشئ قيدًا محاسبيًا بعد التحقق من توازنه (مبدأ القيد المزدوج: مدين = دائن).
    كل سطر يقدر يحمل cost_center_id اختياريًا (لو مُمرَّر) - يتيح استخراج تكلفة أي
    مركز تكلفة مباشرة من الأستاذ العام بدل المرور بجدول وسيط.

    entry_date اختياري - القيود التلقائية (فواتير/مشتريات/مصروفات/رواتب) ما تمرّره
    فتبقى بتاريخ "الآن" كالمعتاد. القيد اليدوي فقط يقدر يمرّر تاريخًا مختلفًا (تصحيح
    بأثر رجعي مثلاً) - وهنا يُتحقَّق من إغلاق الفترة المحاسبية المقابلة لذاك التاريخ.
    allow_closed_period=True يتخطّى هذا التحقق (يُستخدَم فقط من مسار إعادة الفتح
    الخاص بصلاحية عليا، مو مسار الإنشاء العادي).
    """
    total_debit = sum(Decimal(str(l.get("debit", 0))) for l in lines)
    total_credit = sum(Decimal(str(l.get("credit", 0))) for l in lines)

    if total_debit != total_credit:
        raise HTTPException(
            status_code=400,
            detail=f"القيد غير متوازن: مدين {total_debit} \u2260 دائن {total_credit}",
        )

    effective_date = entry_date or datetime.utcnow()
    if not allow_closed_period:
        period_label = effective_date.strftime("%Y-%m")
        period = db.query(AccountingPeriod).filter(AccountingPeriod.period_label == period_label).first()
        if period and period.status == "CLOSED":
            raise HTTPException(
                status_code=400,
                detail=f"الفترة المحاسبية {period_label} مُغلَقة - لا يمكن تسجيل قيد بتاريخ ضمنها إلا بعد إعادة فتحها",
            )

    entry_kwargs = {"memo": memo, "ref_type": ref_type, "ref_id": ref_id, "branch_id": branch_id, "created_by_id": created_by_id}
    if entry_date:
        entry_kwargs["date"] = entry_date
    entry = JournalEntry(**entry_kwargs)
    db.add(entry)
    db.flush()

    for line in lines:
        account = db.query(Account).filter(Account.code == line["account_code"]).first()
        if not account:
            raise HTTPException(status_code=400, detail=f"الحساب {line['account_code']} غير موجود في دليل الحسابات")
        db.add(
            JournalEntryLine(
                journal_entry_id=entry.id,
                account_id=account.id,
                cost_center_id=line.get("cost_center_id"),
                debit=line.get("debit", 0),
                credit=line.get("credit", 0),
            )
        )

    db.flush()
    return entry

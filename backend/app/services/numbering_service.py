"""
توليد أرقام مستندات احترافية وآمنة من التصادم: PREFIX-رمزالفرع-السنة-تسلسل
مثال: INV-BSR-2026-000001

بدل استخدام رقم عشوائي (خطر تصادم unique constraint)، نحسب آخر تسلسل مستخدم فعليًا
لنفس (prefix, branch_code, year) عبر قراءة أعلى رقم موجود، ثم نحاول الإدراج مع إعادة
محاولة تلقائية عند تصادم نادر (سباق بين طلبين متزامنين).
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError


def generate_document_number(
    db: Session,
    *,
    model,
    prefix: str,
    branch_code: str,
    number_column: str = "number",
) -> str:
    year = datetime.now(timezone.utc).year
    base = f"{prefix}-{branch_code}-{year}-"

    last = (
        db.query(model)
        .filter(getattr(model, number_column).like(f"{base}%"))
        .order_by(getattr(model, number_column).desc())
        .first()
    )
    if last:
        try:
            last_seq = int(getattr(last, number_column).split("-")[-1])
        except (ValueError, IndexError):
            last_seq = 0
    else:
        last_seq = 0

    return f"{base}{last_seq + 1:06d}"


def generate_with_retry(db: Session, *, model, prefix: str, branch_code: str, max_attempts: int = 5) -> str:
    """
    يولّد رقمًا ويتحقق من عدم وجوده فعليًا قبل إرجاعه (طبقة حماية إضافية بمستوى التطبيق
    قبل أن يصطدم بـ unique constraint على مستوى قاعدة البيانات).
    """
    for _ in range(max_attempts):
        candidate = generate_document_number(db, model=model, prefix=prefix, branch_code=branch_code)
        exists = db.query(model).filter(model.number == candidate).first()
        if not exists:
            return candidate
    raise RuntimeError("تعذّر توليد رقم مستند فريد بعد عدة محاولات")


def run_with_number_retry(db: Session, create_fn, max_attempts: int = 3):
    """
    طبقة حماية أخيرة ضد سباق نادر بين طلبين متزامنين يولّدان نفس الرقم:
    ينفّذ create_fn() (التي تُنشئ الكيان وتعمل commit)، وإن اصطدمت بـ IntegrityError
    (تصادم unique على العمود number) تعمل rollback وتعيد المحاولة برقم جديد.
    create_fn لا تأخذ أي معامل وتُرجع الكيان المُنشأ بعد commit.
    """
    last_error = None
    for _ in range(max_attempts):
        try:
            return create_fn()
        except IntegrityError as exc:
            db.rollback()
            last_error = exc
            continue
    raise last_error

"""تسجيل دفعة تسديد لمورّد - يُنقص رصيد ذمم الموردين (balance)، ينشئ قيدًا محاسبيًا
(ذمم الموردين مدين / الصندوق دائن) - عكس تمامًا منطق invoice_payment_service.py."""
from decimal import Decimal

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.supplier import Supplier, SupplierPayment
from app.services.accounting_service import create_journal_entry
from app.services import account_codes as AC


def record_supplier_payment(
    db: Session,
    *,
    supplier: Supplier,
    branch_id,
    amount: Decimal,
    payment_method: str,
    note: str | None,
    created_by_id,
) -> SupplierPayment:
    if amount <= 0:
        raise HTTPException(status_code=400, detail="مبلغ الدفعة يجب أن يكون أكبر من صفر")

    current_balance = supplier.balance or Decimal("0")
    if amount > current_balance:
        raise HTTPException(
            status_code=400,
            detail=f"المبلغ يتجاوز الرصيد المستحق للمورّد ({current_balance} د.ع)",
        )

    payment = SupplierPayment(
        supplier_id=supplier.id,
        branch_id=branch_id,
        amount=amount,
        payment_method=payment_method,
        note=note,
        created_by_id=created_by_id,
    )
    db.add(payment)
    db.flush()

    supplier.balance = current_balance - amount

    create_journal_entry(
        db,
        memo=f"تسديد للمورّد {supplier.name}",
        lines=[
            {"account_code": AC.PAYABLES, "debit": amount, "credit": Decimal("0")},
            {"account_code": AC.CASH, "debit": Decimal("0"), "credit": amount},
        ],
        ref_type="supplier_payment",
        ref_id=payment.id,
        branch_id=branch_id,
        created_by_id=created_by_id,
    )

    return payment

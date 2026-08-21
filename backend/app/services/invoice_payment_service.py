"""تسجيل دفعة تسديد على فاتورة بيع - يحدّث paid_amount وحالة الفاتورة تلقائيًا،
ينشئ قيدًا محاسبيًا (الصندوق مدين / ذمم العملاء دائن)، وينقص رصيد ذمم العميل."""
from decimal import Decimal

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.sales import Invoice, InvoicePayment, InvoiceStatus
from app.models.customer import Customer
from app.services.accounting_service import create_journal_entry
from app.services import account_codes as AC


def record_invoice_payment(
    db: Session,
    *,
    invoice: Invoice,
    amount: Decimal,
    payment_method,
    created_by_id,
) -> InvoicePayment:
    if amount <= 0:
        raise HTTPException(status_code=400, detail="مبلغ الدفعة يجب أن يكون أكبر من صفر")

    remaining = invoice.total - invoice.paid_amount
    if amount > remaining:
        raise HTTPException(
            status_code=400,
            detail=f"المبلغ يتجاوز المتبقي على الفاتورة ({remaining} د.ع)",
        )

    payment = InvoicePayment(
        invoice_id=invoice.id,
        amount=amount,
        payment_method=payment_method,
        created_by_id=created_by_id,
    )
    db.add(payment)
    db.flush()

    invoice.paid_amount = invoice.paid_amount + amount
    invoice.status = InvoiceStatus.PAID if invoice.paid_amount >= invoice.total else InvoiceStatus.PARTIALLY_PAID

    create_journal_entry(
        db,
        memo=f"تسديد فاتورة {invoice.number}",
        lines=[
            {"account_code": AC.CASH, "debit": amount, "credit": Decimal("0")},
            {"account_code": AC.RECEIVABLES, "debit": Decimal("0"), "credit": amount},
        ],
        ref_type="invoice_payment",
        ref_id=payment.id,
        branch_id=invoice.branch_id,
        created_by_id=created_by_id,
    )

    if invoice.customer_id:
        customer = db.query(Customer).filter(Customer.id == invoice.customer_id).first()
        if customer:
            customer.balance = (customer.balance or Decimal("0")) - amount

    return payment

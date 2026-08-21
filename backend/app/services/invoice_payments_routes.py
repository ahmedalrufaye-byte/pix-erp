"""
ملاحظة دمج: أضف هذين المسارين لنفس ملف sales.py الموجود عندك (لا داعي
لملف منفصل) - نفس نمط الاستيرادات المستخدمة بباقي مسارات الفاتورة هناك.
"""
import uuid
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_permission, assert_branch_allowed
from app.models.invoice import Invoice
from app.models.invoice_payment import InvoicePayment
from app.services.invoice_payment_service import record_invoice_payment

router = APIRouter()  # أو أضف لنفس router الموجود بـsales.py


class InvoicePaymentCreate(BaseModel):
    amount: float
    payment_method: str = "cash"
    notes: Optional[str] = None


class InvoicePaymentOut(BaseModel):
    id: uuid.UUID
    amount: float
    payment_date: datetime
    payment_method: str
    notes: Optional[str]

    class Config:
        from_attributes = True


@router.post("/sales/invoices/{invoice_id}/payments", response_model=InvoicePaymentOut)
def add_invoice_payment(
    invoice_id: uuid.UUID,
    payload: InvoicePaymentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("sales.record_payment")),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    assert_branch_allowed(current_user, invoice.branch_id)

    payment = record_invoice_payment(
        db,
        invoice_id=invoice_id,
        amount=payload.amount,
        payment_method=payload.payment_method,
        notes=payload.notes,
        current_user=current_user,
    )
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/sales/invoices/{invoice_id}/payments", response_model=List[InvoicePaymentOut])
def list_invoice_payments(
    invoice_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user=Depends(require_permission("sales.view")),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    assert_branch_allowed(current_user, invoice.branch_id)
    return (
        db.query(InvoicePayment)
        .filter(InvoicePayment.invoice_id == invoice_id)
        .order_by(InvoicePayment.payment_date.desc())
        .all()
    )

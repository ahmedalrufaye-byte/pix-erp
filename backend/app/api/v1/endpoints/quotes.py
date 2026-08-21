from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.quote import Quote, QuoteItem, QuoteStatus
from app.models.sales import Invoice, InvoiceItem, InvoiceStatus, PaymentMethod
from app.models.branch import Branch
from app.models.product import Product
from app.models.inventory import StockMovementType
from app.models.role import RoleName
from app.schemas.quote import QuoteCreate, QuoteOut, QuoteConvertRequest
from app.schemas.sales import InvoiceOut
from app.api.deps import require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed, assert_warehouse_allowed
from app.models.user import User
from app.services.numbering_service import generate_with_retry, run_with_number_retry
from app.services.inventory_service import apply_stock_movement
from app.services.accounting_service import create_journal_entry
from app.services.cashbox_service import apply_cash_transaction
from app.services.audit_service import record_audit_event
from app.models.cashbox import CashTransactionType
from app.services import account_codes as AC

router = APIRouter(prefix="/quotes", tags=["عروض الأسعار"])

ACCOUNT_CASH = AC.CASH
ACCOUNT_RECEIVABLES = AC.RECEIVABLES
ACCOUNT_INVENTORY = AC.INVENTORY
ACCOUNT_TAX_PAYABLE = AC.TAX_PAYABLE
ACCOUNT_SALES_REVENUE = AC.SALES_REVENUE
ACCOUNT_COGS = AC.COGS


def _branch_code(db: Session, branch_id) -> str:
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="الفرع غير موجود")
    return branch.code


@router.post("", response_model=QuoteOut, status_code=201)
def create_quote(
    payload: QuoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER, RoleName.SALES_EMPLOYEE)
    ),
):
    """عرض سعر - لا يمس المخزون أو المحاسبة إطلاقًا حتى تحويله فعليًا لفاتورة."""
    assert_branch_allowed(payload.branch_id, current_user)
    if not payload.items:
        raise HTTPException(status_code=400, detail="يجب إضافة صنف واحد على الأقل")

    subtotal = Decimal("0")
    tax_total = Decimal("0")
    items = []
    for item in payload.items:
        line_total = item.quantity * item.unit_price
        line_tax = line_total * (item.tax_rate / 100)
        subtotal += line_total
        tax_total += line_tax
        items.append(QuoteItem(product_id=item.product_id, quantity=item.quantity, unit_price=item.unit_price, tax_rate=item.tax_rate, total=line_total))

    total = subtotal + tax_total - payload.discount

    def _create():
        number = generate_with_retry(db, model=Quote, prefix="QT", branch_code=_branch_code(db, payload.branch_id))
        quote = Quote(
            number=number,
            branch_id=payload.branch_id,
            customer_id=payload.customer_id,
            created_by_id=current_user.id,
            status=QuoteStatus.DRAFT,
            subtotal=subtotal,
            discount=payload.discount,
            tax_total=tax_total,
            total=total,
            valid_until=payload.valid_until,
            items=items,
        )
        db.add(quote)
        record_audit_event(db, actor_id=current_user.id, action="quote.create", entity_type="quote", entity_id=None, branch_id=payload.branch_id)
        db.commit()
        db.refresh(quote)
        return quote

    return run_with_number_retry(db, _create)


@router.get("", response_model=list[QuoteOut])
def list_quotes(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(Quote)
    if effective_branch:
        query = query.filter(Quote.branch_id == effective_branch)
    return query.order_by(Quote.created_at.desc()).limit(100).all()


@router.get("/{quote_id}", response_model=QuoteOut)
def get_quote(quote_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="عرض السعر غير موجود")
    effective_branch = resolve_branch_scope(str(quote.branch_id), current_user)
    if effective_branch and str(quote.branch_id) != effective_branch:
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الاطلاع على عرض سعر فرع آخر")
    return quote


@router.post("/{quote_id}/send", response_model=QuoteOut)
def mark_sent(quote_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="عرض السعر غير موجود")
    assert_branch_allowed(quote.branch_id, current_user)
    if quote.status != QuoteStatus.DRAFT:
        raise HTTPException(status_code=400, detail="عرض السعر ليس بحالة مسودة")
    quote.status = QuoteStatus.SENT
    db.commit()
    db.refresh(quote)
    return quote


@router.post("/{quote_id}/convert", response_model=InvoiceOut, status_code=201)
def convert_to_invoice(
    quote_id: str,
    payload: QuoteConvertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER, RoleName.SALES_EMPLOYEE)
    ),
):
    """يحوّل عرض السعر فعليًا لفاتورة بيع كاملة (يخصم المخزون وينشئ القيود) - نفس منطق /sales/invoices."""
    quote = db.query(Quote).filter(Quote.id == quote_id).with_for_update().first()
    if not quote:
        raise HTTPException(status_code=404, detail="عرض السعر غير موجود")
    assert_branch_allowed(quote.branch_id, current_user)
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)
    if quote.status not in {QuoteStatus.DRAFT, QuoteStatus.SENT, QuoteStatus.ACCEPTED}:
        raise HTTPException(status_code=400, detail="لا يمكن تحويل عرض سعر مرفوض أو منتهي أو محوَّل مسبقًا")

    payment_method = PaymentMethod(payload.payment_method)
    is_cash = payment_method in {PaymentMethod.CASH, PaymentMethod.CARD, PaymentMethod.BANK_TRANSFER}

    def _create():
        number = generate_with_retry(db, model=Invoice, prefix="INV", branch_code=_branch_code(db, quote.branch_id))
        invoice_items = [
            InvoiceItem(product_id=i.product_id, quantity=i.quantity, unit_price=i.unit_price, tax_rate=i.tax_rate, total=i.total)
            for i in quote.items
        ]
        invoice = Invoice(
            number=number,
            branch_id=quote.branch_id,
            warehouse_id=payload.warehouse_id,
            customer_id=quote.customer_id,
            salesperson_id=current_user.id,
            payment_method=payment_method,
            status=InvoiceStatus.PAID if is_cash else InvoiceStatus.UNPAID,
            subtotal=quote.subtotal,
            discount=quote.discount,
            tax_total=quote.tax_total,
            total=quote.total,
            paid_amount=quote.total if is_cash else Decimal("0"),
            items=invoice_items,
        )
        db.add(invoice)
        db.flush()

        cost_of_goods = Decimal("0")
        for i in quote.items:
            product = db.query(Product).filter(Product.id == i.product_id).first()
            if not product:
                raise HTTPException(status_code=404, detail="أحد المنتجات غير موجود")
            apply_stock_movement(
                db,
                product_id=i.product_id,
                warehouse_id=payload.warehouse_id,
                movement_type=StockMovementType.SALE_OUT,
                quantity=i.quantity,
                unit_cost=product.cost_price,
                ref_type="invoice",
                ref_id=invoice.id,
                created_by_id=current_user.id,
            )
            cost_of_goods += i.quantity * product.cost_price

        debit_account = ACCOUNT_CASH if is_cash else ACCOUNT_RECEIVABLES
        lines = [
            {"account_code": debit_account, "debit": quote.total, "credit": Decimal("0")},
            {"account_code": ACCOUNT_SALES_REVENUE, "debit": Decimal("0"), "credit": quote.subtotal - quote.discount},
        ]
        if quote.tax_total > 0:
            lines.append({"account_code": ACCOUNT_TAX_PAYABLE, "debit": Decimal("0"), "credit": quote.tax_total})
        create_journal_entry(db, memo=f"فاتورة بيع {invoice.number} (من عرض سعر {quote.number})", lines=lines, ref_type="invoice", ref_id=invoice.id, branch_id=quote.branch_id, created_by_id=current_user.id)

        if cost_of_goods > 0:
            create_journal_entry(
                db,
                memo=f"تكلفة البضاعة المباعة - فاتورة {invoice.number}",
                lines=[
                    {"account_code": ACCOUNT_COGS, "debit": cost_of_goods, "credit": Decimal("0")},
                    {"account_code": ACCOUNT_INVENTORY, "debit": Decimal("0"), "credit": cost_of_goods},
                ],
                ref_type="invoice_cogs",
                ref_id=invoice.id,
                branch_id=quote.branch_id,
                created_by_id=current_user.id,
            )
        if is_cash:
            apply_cash_transaction(
                db, branch_id=quote.branch_id, type=CashTransactionType.RECEIPT, amount=quote.total,
                memo=f"فاتورة من عرض سعر {quote.number}", ref_type="invoice", ref_id=invoice.id, created_by_id=current_user.id,
            )

        quote.status = QuoteStatus.CONVERTED
        quote.converted_invoice_id = invoice.id
        record_audit_event(db, actor_id=current_user.id, action="quote.convert", entity_type="quote", entity_id=quote.id, branch_id=quote.branch_id)

        db.commit()
        db.refresh(invoice)
        return invoice

    return run_with_number_retry(db, _create)

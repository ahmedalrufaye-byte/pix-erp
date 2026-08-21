from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.sales import (
    Invoice,
    InvoiceItem,
    InvoiceStatus,
    PaymentMethod,
    SalesReturn,
    SalesReturnItem,
    SalesReturnStatus,
)
from app.models.product import Product
from app.models.branch import Branch
from app.models.customer import Customer
from app.models.inventory import StockMovementType
from app.models.role import RoleName
from app.schemas.sales import (
    InvoiceCreate,
    InvoiceOut,
    SalesReturnCreate,
    SalesReturnOut,
    InvoicePaymentCreate,
    InvoicePaymentOut,
)
from app.api.deps import require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed, assert_warehouse_allowed
from app.models.user import User
from app.services.inventory_service import apply_stock_movement
from app.services.accounting_service import create_journal_entry
from app.services.cashbox_service import apply_cash_transaction
from app.services.numbering_service import generate_with_retry, run_with_number_retry
from app.services.approval_service import discount_requires_approval, create_approval_request
from app.services.audit_service import record_audit_event
from app.models.cashbox import CashTransactionType
from app.services import account_codes as AC
from app.services.invoice_pdf_service import build_sales_invoice_pdf
from app.services.invoice_payment_service import record_invoice_payment
from app.models.sales import InvoicePayment
from fastapi.responses import Response

router = APIRouter(prefix="/sales", tags=["المبيعات"])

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


@router.post("/invoices", response_model=InvoiceOut, status_code=201)
def create_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER, RoleName.SALES_EMPLOYEE)
    ),
):
    """
    إنشاء فاتورة بيع:
    1) يتحقق أن الفرع/المخزن المطلوبين فعليًا فرع المستخدم (لغير الإدارة المركزية) - يمنع
       أي محاولة لموظف مبيعات بفرع "أ" أن يبيع أو يخصم من مخزون فرع "ب".
    2) يحسب الإجماليات من أسعار البيع (لا علاقة لموظف المبيعات بسعر التكلفة).
    3) خصم أعلى من 10% من الإجمالي يُحوَّل تلقائيًا لطلب موافقة بدل تنفيذه مباشرة.
    4) يخصم المخزون فعليًا (حركة SALE_OUT) لكل صنف، وينشئ قيدًا محاسبيًا متوازنًا.
    كل ذلك ضمن معاملة واحدة - أي فشل يُلغي كل الخطوات.
    """
    assert_branch_allowed(payload.branch_id, current_user)
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)

    if not payload.items:
        raise HTTPException(status_code=400, detail="يجب إضافة صنف واحد على الأقل للفاتورة")
    if payload.currency not in {"IQD", "USD"}:
        raise HTTPException(status_code=400, detail="العملة يجب أن تكون IQD أو USD")
    if payload.exchange_rate <= 0:
        raise HTTPException(status_code=400, detail="سعر الصرف يجب أن يكون أكبر من صفر")

    subtotal = Decimal("0")
    tax_total = Decimal("0")
    invoice_items = []

    for item in payload.items:
        gross_line = item.quantity * item.unit_price
        item_discount = gross_line * (item.discount_percent / 100)
        line_total = gross_line - item_discount
        line_tax = line_total * (item.tax_rate / 100)
        subtotal += line_total
        tax_total += line_tax
        invoice_items.append(
            InvoiceItem(
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                discount_percent=item.discount_percent,
                description=item.description,
                total=line_total,
            )
        )

    if discount_requires_approval(subtotal, payload.discount) and current_user.role.name not in {
        RoleName.SUPER_ADMIN,
        RoleName.GENERAL_MANAGER,
    }:
        raise HTTPException(
            status_code=202,
            detail=(
                "نسبة الخصم تتجاوز 10% من الفاتورة وتتطلب موافقة مدير الفرع أو الإدارة المركزية. "
                "استخدم /sales/invoices/discount-approval-request لإرسال طلب موافقة أولاً"
            ),
        )

    total = subtotal + tax_total - payload.discount
    is_cash = payload.payment_method in {PaymentMethod.CASH, PaymentMethod.CARD, PaymentMethod.BANK_TRANSFER}

    def _create():
        number = generate_with_retry(db, model=Invoice, prefix="INV", branch_code=_branch_code(db, payload.branch_id))
        invoice = Invoice(
            number=number,
            branch_id=payload.branch_id,
            warehouse_id=payload.warehouse_id,
            customer_id=payload.customer_id,
            salesperson_id=current_user.id,
            payment_method=payload.payment_method,
            status=InvoiceStatus.PAID if is_cash else InvoiceStatus.UNPAID,
            subtotal=subtotal,
            discount=payload.discount,
            tax_total=tax_total,
            total=total,
            paid_amount=total if is_cash else Decimal("0"),
            due_date=payload.due_date,
            notes=payload.notes,
            currency=payload.currency,
            exchange_rate=payload.exchange_rate,
            items=invoice_items,
        )
        # نترك issue_date فارغًا عمدًا لو ما جاء بالطلب (يخلّي server_default=now() يشتغل تلقائيًا) -
        # تعيينه صراحة بـ None يكتب NULL حرفيًا بدل تفعيل الافتراضي، فنتحقق أولاً
        if payload.issue_date:
            invoice.issue_date = payload.issue_date
        db.add(invoice)
        db.flush()

        # فاتورة آجلة (CREDIT) تزيد رصيد ذمم العميل فورًا - يقابلها نقصان عند كل دفعة تسديد لاحقة
        # (invoice_payment_service.py)، هذا ما كان موجودًا سابقًا وهو ضروري لصفحة "إشعارات دائنة"
        if not is_cash and payload.customer_id:
            customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
            if customer:
                customer.balance = (customer.balance or Decimal("0")) + total

        cost_of_goods = Decimal("0")
        for item in payload.items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if not product:
                raise HTTPException(status_code=404, detail="أحد المنتجات غير موجود")
            apply_stock_movement(
                db,
                product_id=item.product_id,
                warehouse_id=payload.warehouse_id,
                movement_type=StockMovementType.SALE_OUT,
                quantity=item.quantity,
                unit_cost=product.cost_price,
                ref_type="invoice",
                ref_id=invoice.id,
                created_by_id=current_user.id,
            )
            cost_of_goods += item.quantity * product.cost_price

        debit_account = ACCOUNT_CASH if is_cash else ACCOUNT_RECEIVABLES
        lines = [
            {"account_code": debit_account, "debit": total, "credit": Decimal("0")},
            {"account_code": ACCOUNT_SALES_REVENUE, "debit": Decimal("0"), "credit": subtotal - payload.discount},
        ]
        if tax_total > 0:
            lines.append({"account_code": ACCOUNT_TAX_PAYABLE, "debit": Decimal("0"), "credit": tax_total})

        create_journal_entry(
            db,
            memo=f"فاتورة بيع {invoice.number}",
            lines=lines,
            ref_type="invoice",
            ref_id=invoice.id,
            branch_id=payload.branch_id,
            created_by_id=current_user.id,
        )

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
                branch_id=payload.branch_id,
                created_by_id=current_user.id,
            )

        if is_cash:
            apply_cash_transaction(
                db,
                branch_id=payload.branch_id,
                type=CashTransactionType.RECEIPT,
                amount=total,
                memo=f"فاتورة بيع نقدية {invoice.number}",
                ref_type="invoice",
                ref_id=invoice.id,
                created_by_id=current_user.id,
            )

        record_audit_event(
            db,
            actor_id=current_user.id,
            action="sales.invoice.create",
            entity_type="invoice",
            entity_id=invoice.id,
            branch_id=payload.branch_id,
        )

        db.commit()
        db.refresh(invoice)
        return invoice

    return run_with_number_retry(db, _create)


@router.post("/invoices/discount-approval-request", status_code=201)
def request_discount_approval(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.BRANCH_MANAGER, RoleName.SALES_EMPLOYEE)
    ),
):
    """يسجّل طلب موافقة على خصم فاتورة (لم تُنشأ الفاتورة بعد) بانتظار اعتماد مدير الفرع أو الإدارة المركزية."""
    assert_branch_allowed(payload.branch_id, current_user)
    subtotal = sum((i.quantity * i.unit_price for i in payload.items), Decimal("0"))
    req = create_approval_request(
        db,
        kind="invoice_discount",
        ref_type="invoice_draft",
        ref_id=current_user.id,  # لا يوجد ref فعلي بعد؛ يُستخدم فقط للتتبع اليدوي حاليًا
        branch_id=payload.branch_id,
        requested_by_id=current_user.id,
        amount=payload.discount,
    )
    db.commit()
    return {"approval_request_id": req.id, "status": req.status, "subtotal": subtotal, "discount": payload.discount}


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    effective_branch = resolve_branch_scope(str(invoice.branch_id), current_user)
    if effective_branch and str(invoice.branch_id) != effective_branch:
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الاطلاع على فاتورة فرع آخر")
    return invoice


@router.get("/invoices/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    فاتورة بيع قابلة للطباعة/الحفظ بصيغة PDF - تصميم مبني على مرجع بصري قدّمه المستخدم.
    ملاحظة: يتطلب وجود ملف خط عربي حقيقي (Tajawal-Regular.ttf) بمسار
    backend/app/assets/fonts/ وإلا يظهر النص العربي بخط بديل لا يدعمه بشكل صحيح.
    """
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    effective_branch = resolve_branch_scope(str(invoice.branch_id), current_user)
    if effective_branch and str(invoice.branch_id) != effective_branch:
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الاطلاع على فاتورة فرع آخر")

    branch = db.query(Branch).filter(Branch.id == invoice.branch_id).first()
    customer = db.query(Customer).filter(Customer.id == invoice.customer_id).first() if invoice.customer_id else None
    products = {p.id: p.name for p in db.query(Product).filter(
        Product.id.in_([it.product_id for it in invoice.items])
    ).all()}

    payment_labels = {"CASH": "نقدي", "CARD": "بطاقة", "BANK_TRANSFER": "حوالة بنكية", "CREDIT": "آجل"}

    pdf_bytes = build_sales_invoice_pdf(
        company_name="نظام إدارة الشركة",
        branch_name=branch.name if branch else "—",
        invoice_number=invoice.number,
        issue_date=invoice.issue_date.strftime("%Y-%m-%d"),
        customer_name=customer.name if customer else "عميل نقدي",
        customer_address=customer.address if customer else "",
        customer_phone=customer.phone if customer else "",
        payment_method_label=payment_labels.get(invoice.payment_method.value, invoice.payment_method.value),
        items=[
            {
                "name": products.get(it.product_id, "—"),
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "total": it.total,
            }
            for it in invoice.items
        ],
        subtotal=invoice.subtotal,
        discount=invoice.discount,
        tax_total=invoice.tax_total,
        total=invoice.total,
        paid_amount=invoice.paid_amount,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{invoice.number}.pdf"'},
    )


@router.post("/invoices/{invoice_id}/payments", response_model=InvoicePaymentOut, status_code=201)
def create_invoice_payment(
    invoice_id: str,
    payload: InvoicePaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    تسجيل دفعة تسديد (كاملة أو جزئية) على فاتورة - يحدّث المبلغ المدفوع وحالة الفاتورة
    (UNPAID/PARTIALLY_PAID/PAID) تلقائيًا، وينشئ قيدًا محاسبيًا (الصندوق مدين/ذمم العملاء دائن).
    """
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    assert_branch_allowed(invoice.branch_id, current_user)

    payment = record_invoice_payment(
        db,
        invoice=invoice,
        amount=payload.amount,
        payment_method=payload.payment_method,
        created_by_id=current_user.id,
    )
    record_audit_event(
        db, actor_id=current_user.id, action="sales.invoice.payment", entity_type="invoice_payment", entity_id=payment.id, branch_id=invoice.branch_id
    )
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/invoices/{invoice_id}/payments", response_model=list[InvoicePaymentOut])
def list_invoice_payments(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة غير موجودة")
    assert_branch_allowed(invoice.branch_id, current_user)
    return db.query(InvoicePayment).filter(InvoicePayment.invoice_id == invoice_id).order_by(InvoicePayment.paid_at.desc()).all()


@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(
    branch_id: str | None = Query(None, description="فلترة بفرع معيّن - متاح للإدارة المركزية فقط"),
    number: str | None = Query(None, description="بحث برقم الفاتورة (مطابقة جزئية) - يُستخدم لاستدعاء فاتورة محددة بسرعة"),
    customer_name: str | None = Query(None, description="بحث باسم العميل (مطابقة جزئية)"),
    date_from: str | None = Query(None, description="تاريخ إصدار من"),
    date_to: str | None = Query(None, description="تاريخ إصدار إلى"),
    amount_min: Decimal | None = Query(None, description="الحد الأدنى لإجمالي الفاتورة"),
    amount_max: Decimal | None = Query(None, description="الحد الأقصى لإجمالي الفاتورة"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    عرض الفواتير. الإدارة المركزية (Super Admin/General Manager/Accountant) تشوف كل الفروع
    أو تفلتر بفرع محدد. بقية الأدوار (مدير فرع، مبيعات) تُقيَّد إجباريًا بفرعها فقط.
    البحث برقم الفاتورة (number) يتجاوز حد الـ100 الافتراضي لأن النتائج المطابقة قليلة أصلًا.
    نفس الشي لأي فلتر بحث آخر (اسم عميل/تاريخ/مبلغ) - أي فلتر مُفعَّل يوسّع الحد لـ200.
    """
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(Invoice)
    if effective_branch:
        query = query.filter(Invoice.branch_id == effective_branch)
    if number:
        query = query.filter(Invoice.number.ilike(f"%{number}%"))
    if customer_name:
        query = query.join(Customer, Invoice.customer_id == Customer.id).filter(Customer.name.ilike(f"%{customer_name}%"))
    if date_from:
        query = query.filter(Invoice.issue_date >= date_from)
    if date_to:
        query = query.filter(Invoice.issue_date <= date_to)
    if amount_min is not None:
        query = query.filter(Invoice.total >= amount_min)
    if amount_max is not None:
        query = query.filter(Invoice.total <= amount_max)

    has_search = any([number, customer_name, date_from, date_to, amount_min is not None, amount_max is not None])
    limit = 200 if has_search else 100
    return query.order_by(Invoice.issue_date.desc()).limit(limit).all()


# ---------------------------------------------------------------------------
# مرتجعات المبيعات
# ---------------------------------------------------------------------------


@router.post("/returns", response_model=SalesReturnOut, status_code=201)
def create_sales_return(
    payload: SalesReturnCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER, RoleName.SALES_EMPLOYEE)
    ),
):
    """
    مرتجع بيع مرتبط إجباريًا بفاتورة أصلية: يعيد الكمية للمخزون وينشئ قيدًا محاسبيًا عكسيًا
    (تخفيض الإيرادات + استرجاع تكلفة البضاعة للمخزون) وقيد استرداد نقدي إن كانت الفاتورة نقدية.
    """
    invoice = db.query(Invoice).filter(Invoice.id == payload.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="الفاتورة الأصلية غير موجودة")
    assert_branch_allowed(invoice.branch_id, current_user)
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)

    if not payload.items:
        raise HTTPException(status_code=400, detail="يجب تحديد صنف واحد على الأقل للمرتجع")

    total = Decimal("0")
    return_items = []
    cost_of_goods = Decimal("0")
    for item in payload.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="أحد المنتجات غير موجود")
        line_total = item.quantity * item.unit_price
        total += line_total
        cost_of_goods += item.quantity * product.cost_price
        return_items.append(
            SalesReturnItem(product_id=item.product_id, quantity=item.quantity, unit_price=item.unit_price, total=line_total, reason=item.reason)
        )

    def _create():
        number = generate_with_retry(db, model=SalesReturn, prefix="SRET", branch_code=_branch_code(db, invoice.branch_id))
        sr = SalesReturn(
            number=number,
            invoice_id=invoice.id,
            branch_id=invoice.branch_id,
            warehouse_id=payload.warehouse_id,
            created_by_id=current_user.id,
            status=SalesReturnStatus.CONFIRMED,
            total=total,
            reason=payload.reason,
            items=return_items,
        )
        db.add(sr)
        db.flush()

        for item in payload.items:
            apply_stock_movement(
                db,
                product_id=item.product_id,
                warehouse_id=payload.warehouse_id,
                movement_type=StockMovementType.RETURN_IN,
                quantity=item.quantity,
                ref_type="sales_return",
                ref_id=sr.id,
                created_by_id=current_user.id,
            )

        is_cash = invoice.payment_method in {PaymentMethod.CASH, PaymentMethod.CARD, PaymentMethod.BANK_TRANSFER}
        credit_account = ACCOUNT_CASH if is_cash else ACCOUNT_RECEIVABLES
        create_journal_entry(
            db,
            memo=f"مرتجع بيع {sr.number} على الفاتورة {invoice.number}",
            lines=[
                {"account_code": ACCOUNT_SALES_REVENUE, "debit": total, "credit": Decimal("0")},
                {"account_code": credit_account, "debit": Decimal("0"), "credit": total},
            ],
            ref_type="sales_return",
            ref_id=sr.id,
            branch_id=invoice.branch_id,
            created_by_id=current_user.id,
        )
        if cost_of_goods > 0:
            create_journal_entry(
                db,
                memo=f"استرجاع تكلفة بضاعة - مرتجع {sr.number}",
                lines=[
                    {"account_code": ACCOUNT_INVENTORY, "debit": cost_of_goods, "credit": Decimal("0")},
                    {"account_code": ACCOUNT_COGS, "debit": Decimal("0"), "credit": cost_of_goods},
                ],
                ref_type="sales_return_cogs",
                ref_id=sr.id,
                branch_id=invoice.branch_id,
                created_by_id=current_user.id,
            )
        if is_cash:
            apply_cash_transaction(
                db,
                branch_id=invoice.branch_id,
                type=CashTransactionType.PAYMENT,
                amount=total,
                memo=f"استرداد نقدي - مرتجع {sr.number}",
                ref_type="sales_return",
                ref_id=sr.id,
                created_by_id=current_user.id,
            )

        record_audit_event(
            db,
            actor_id=current_user.id,
            action="sales.return.create",
            entity_type="sales_return",
            entity_id=sr.id,
            branch_id=invoice.branch_id,
        )
        db.commit()
        db.refresh(sr)
        return sr

    return run_with_number_retry(db, _create)


@router.get("/returns", response_model=list[SalesReturnOut])
def list_sales_returns(
    branch_id: str | None = Query(None),
    invoice_id: str | None = Query(None, description="فلترة بفاتورة أصلية معينة - لعرض مرتجعات فاتورة محددة"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(SalesReturn)
    if effective_branch:
        query = query.filter(SalesReturn.branch_id == effective_branch)
    if invoice_id:
        query = query.filter(SalesReturn.invoice_id == invoice_id)
    return query.order_by(SalesReturn.created_at.desc()).limit(100).all()


@router.get("/returns/{return_id}", response_model=SalesReturnOut)
def get_sales_return(
    return_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """تفاصيل مرتجع بيع واحد (بما فيها كل أصنافه) - تُستخدم لعرض تفاصيل المرتجع بالواجهة."""
    sr = db.query(SalesReturn).filter(SalesReturn.id == return_id).first()
    if not sr:
        raise HTTPException(status_code=404, detail="المرتجع غير موجود")
    assert_branch_allowed(sr.branch_id, current_user)
    return sr

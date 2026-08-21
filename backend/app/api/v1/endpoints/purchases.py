from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.purchase import (
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseOrderStatus,
    PurchaseReturn,
    PurchaseReturnItem,
    PurchaseReturnStatus,
)
from app.models.supplier import Supplier
from app.models.branch import Branch
from app.models.product import Product
from app.models.inventory import StockMovementType
from app.models.role import RoleName
from app.schemas.purchase import (
    PurchaseOrderCreate,
    PurchaseOrderOut,
    SupplierCreate,
    SupplierOut,
    PurchaseReturnCreate,
    PurchaseReturnOut,
    SupplierPaymentCreate,
    SupplierPaymentOut,
)
from app.api.deps import require_permission, require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed, assert_warehouse_allowed
from app.models.user import User
from app.services.purchase_service import receive_purchase_order
from app.services.inventory_service import apply_stock_movement
from app.services.accounting_service import create_journal_entry
from app.services.numbering_service import generate_with_retry, run_with_number_retry
from app.services.audit_service import record_audit_event
from app.services.notification_service import notify
from app.models.audit import NotificationType
from app.services import account_codes as AC
from app.services.purchase_pdf_service import build_purchase_order_pdf
from app.services.supplier_payment_service import record_supplier_payment
from app.models.supplier import SupplierPayment

router = APIRouter(prefix="/purchases", tags=["المشتريات"])

ACCOUNT_INVENTORY = AC.INVENTORY
ACCOUNT_PAYABLE = AC.PAYABLES


def _branch_code(db: Session, branch_id) -> str:
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="الفرع غير موجود")
    return branch.code


# ---------------------------------------------------------------------------
# الموردون
# ---------------------------------------------------------------------------


@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Supplier).filter(Supplier.is_active.is_(True)).order_by(Supplier.name).all()


@router.post("/suppliers", response_model=SupplierOut, status_code=201)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    supplier = Supplier(**payload.model_dump(), balance=Decimal("0"))
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


@router.post("/suppliers/{supplier_id}/payments", response_model=SupplierPaymentOut, status_code=201)
def create_supplier_payment(
    supplier_id: str,
    payload: SupplierPaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("purchases.create")),
):
    """تسجيل دفعة تسديد للمورّد - ينقص رصيد ذمم الموردين وينشئ قيدًا محاسبيًا (ذمم الموردين مدين/الصندوق دائن)."""
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="المورّد غير موجود")
    assert_branch_allowed(payload.branch_id, current_user)

    payment = record_supplier_payment(
        db,
        supplier=supplier,
        branch_id=payload.branch_id,
        amount=payload.amount,
        payment_method=payload.payment_method,
        note=payload.note,
        created_by_id=current_user.id,
    )
    record_audit_event(
        db, actor_id=current_user.id, action="purchases.supplier.payment", entity_type="supplier_payment", entity_id=payment.id, branch_id=payload.branch_id
    )
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/suppliers/{supplier_id}/payments", response_model=list[SupplierPaymentOut])
def list_supplier_payments(supplier_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(SupplierPayment).filter(SupplierPayment.supplier_id == supplier_id).order_by(SupplierPayment.paid_at.desc()).all()


# ---------------------------------------------------------------------------
# أوامر الشراء
# ---------------------------------------------------------------------------


@router.post("/orders", response_model=PurchaseOrderOut, status_code=201)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("purchases.create")),
):
    """ينشئ أمر شراء بحالة DRAFT فقط - لا يمس المخزون أو المحاسبة حتى الاستلام الفعلي."""
    assert_branch_allowed(payload.branch_id, current_user)
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)

    if not payload.items:
        raise HTTPException(status_code=400, detail="يجب إضافة صنف واحد على الأقل")

    subtotal = Decimal("0")
    items = []
    for item in payload.items:
        line_total = item.quantity * item.unit_cost
        subtotal += line_total
        items.append(PurchaseOrderItem(
            product_id=item.product_id,
            quantity=item.quantity,
            unit_cost=item.unit_cost,
            description=item.description,
            total=line_total,
        ))

    if payload.discount < 0:
        raise HTTPException(status_code=400, detail="مبلغ الخصم لا يمكن أن يكون سالبًا")
    if payload.discount > subtotal:
        raise HTTPException(status_code=400, detail="مبلغ الخصم لا يمكن أن يتجاوز الإجمالي الفرعي")
    if payload.shipping < 0:
        raise HTTPException(status_code=400, detail="مبلغ الشحن لا يمكن أن يكون سالبًا")
    if payload.pay_immediately and not payload.receive_immediately:
        raise HTTPException(status_code=400, detail="لازم تفعيل \"استلام فوري\" أولاً قبل تسجيل دفعة فورية")

    def _create():
        number = generate_with_retry(db, model=PurchaseOrder, prefix="PO", branch_code=_branch_code(db, payload.branch_id))
        total_after_discount = subtotal - payload.discount + payload.shipping
        po = PurchaseOrder(
            number=number,
            branch_id=payload.branch_id,
            warehouse_id=payload.warehouse_id,
            supplier_id=payload.supplier_id,
            created_by_id=current_user.id,
            status=PurchaseOrderStatus.DRAFT,
            subtotal=subtotal,
            discount=payload.discount,
            shipping=payload.shipping,
            total=total_after_discount,
            note=payload.note,
            items=items,
        )
        # نترك order_date فارغًا هنا عمدًا لو ما جاء بالطلب (يخلّي server_default=now() يشتغل تلقائيًا) -
        # تعيينه صراحة بـ None يكتب NULL حرفيًا بدل تفعيل الافتراضي، فنتحقق أولاً
        if payload.order_date:
            po.order_date = payload.order_date
        db.add(po)
        record_audit_event(
            db,
            actor_id=current_user.id,
            action="purchases.order.create",
            entity_type="purchase_order",
            entity_id=None,
            branch_id=payload.branch_id,
        )

        # استلام فوري (اختياري) - يدمج الإنشاء + الاستلام بخطوة واحدة بدل زرين منفصلين
        if payload.receive_immediately:
            db.flush()  # نحتاج po.id فعليًا قبل استدعاء الاستلام
            receive_purchase_order(db, purchase_order=po, received_by_id=current_user.id)

            # دفعة فورية للمورّد (اختياري، يتطلب الاستلام الفوري أعلاه لأن الذمة الدائنة تُنشأ وقت الاستلام فقط)
            if payload.pay_immediately:
                supplier = db.query(Supplier).filter(Supplier.id == payload.supplier_id).first()
                pay_amount = payload.payment_amount if payload.payment_amount is not None else po.total
                record_supplier_payment(
                    db,
                    supplier=supplier,
                    branch_id=payload.branch_id,
                    amount=pay_amount,
                    payment_method=payload.payment_method,
                    note="دفعة فورية عند إنشاء أمر الشراء",
                    created_by_id=current_user.id,
                )

        db.commit()
        db.refresh(po)
        return po

    return run_with_number_retry(db, _create)


@router.get("/orders", response_model=list[PurchaseOrderOut])
def list_purchase_orders(
    branch_id: str | None = Query(None),
    number: str | None = Query(None, description="بحث برقم أمر الشراء (مطابقة جزئية)"),
    supplier_name: str | None = Query(None, description="بحث باسم المورّد (مطابقة جزئية)"),
    date_from: str | None = Query(None, description="تاريخ الأمر من"),
    date_to: str | None = Query(None, description="تاريخ الأمر إلى"),
    amount_min: Decimal | None = Query(None, description="الحد الأدنى لإجمالي الأمر"),
    amount_max: Decimal | None = Query(None, description="الحد الأقصى لإجمالي الأمر"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(PurchaseOrder)
    if effective_branch:
        query = query.filter(PurchaseOrder.branch_id == effective_branch)
    if number:
        query = query.filter(PurchaseOrder.number.ilike(f"%{number}%"))
    if supplier_name:
        query = query.join(Supplier, PurchaseOrder.supplier_id == Supplier.id).filter(Supplier.name.ilike(f"%{supplier_name}%"))
    if date_from:
        query = query.filter(PurchaseOrder.order_date >= date_from)
    if date_to:
        query = query.filter(PurchaseOrder.order_date <= date_to)
    if amount_min is not None:
        query = query.filter(PurchaseOrder.total >= amount_min)
    if amount_max is not None:
        query = query.filter(PurchaseOrder.total <= amount_max)

    has_search = any([number, supplier_name, date_from, date_to, amount_min is not None, amount_max is not None])
    limit = 200 if has_search else 100
    return query.order_by(PurchaseOrder.order_date.desc()).limit(limit).all()


@router.get("/orders/{order_id}", response_model=PurchaseOrderOut)
def get_purchase_order(order_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")
    effective_branch = resolve_branch_scope(str(po.branch_id), current_user)
    if effective_branch and str(po.branch_id) != effective_branch:
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الاطلاع على أمر شراء فرع آخر")
    return po


@router.get("/orders/{order_id}/pdf")
def get_purchase_order_pdf(order_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """أمر شراء قابل للطباعة/الحفظ بصيغة PDF - نفس متطلبات خط Tajawal الموضحة بـ get_invoice_pdf."""
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")
    effective_branch = resolve_branch_scope(str(po.branch_id), current_user)
    if effective_branch and str(po.branch_id) != effective_branch:
        raise HTTPException(status_code=403, detail="لا تملك صلاحية الاطلاع على أمر شراء فرع آخر")

    branch = db.query(Branch).filter(Branch.id == po.branch_id).first()
    supplier = db.query(Supplier).filter(Supplier.id == po.supplier_id).first()
    products = {p.id: p.name for p in db.query(Product).filter(
        Product.id.in_([it.product_id for it in po.items])
    ).all()}

    status_labels = {"DRAFT": "مسودة", "RECEIVED": "مستلم", "CANCELLED": "ملغى"}

    pdf_bytes = build_purchase_order_pdf(
        company_name="نظام إدارة الشركة",
        branch_name=branch.name if branch else "—",
        order_number=po.number,
        order_date=po.order_date.strftime("%Y-%m-%d"),
        status_label=status_labels.get(po.status.value, po.status.value),
        supplier_name=supplier.name if supplier else "—",
        supplier_phone=supplier.phone if supplier else "",
        supplier_address=supplier.address if supplier else "",
        note=po.note or "",
        items=[
            {
                "name": products.get(it.product_id, "—"),
                "quantity": it.quantity,
                "unit_cost": it.unit_cost,
                "total": it.total,
                "description": it.description,
            }
            for it in po.items
        ],
        subtotal=po.subtotal,
        discount=po.discount,
        shipping=po.shipping,
        total=po.total,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{po.number}.pdf"'},
    )


@router.post("/orders/{order_id}/receive", response_model=PurchaseOrderOut)
def receive_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("purchases.receive")),
):
    """
    استلام أمر شراء: يزيد المخزون فعليًا (المتوسط المرجّح لتحديث سعر التكلفة)، ينشئ قيدًا
    محاسبيًا (مخزون مدين/موردون دائن)، ويزيد رصيد ذمم المورد الدائنة.
    """
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).with_for_update().first()
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")
    assert_branch_allowed(po.branch_id, current_user)

    receive_purchase_order(db, purchase_order=po, received_by_id=current_user.id)
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="purchases.order.receive",
        entity_type="purchase_order",
        entity_id=po.id,
        branch_id=po.branch_id,
    )
    notify(
        db,
        title=f"تم استلام أمر شراء {po.number}",
        body=f"إجمالي {po.total} دينار",
        branch_id=po.branch_id,
        type=NotificationType.PURCHASE_RECEIVED,
        ref_type="purchase_order",
        ref_id=po.id,
    )
    db.commit()
    db.refresh(po)
    return po


@router.post("/orders/{order_id}/cancel", response_model=PurchaseOrderOut)
def cancel_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("purchases.create")),
):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="أمر الشراء غير موجود")
    assert_branch_allowed(po.branch_id, current_user)
    if po.status != PurchaseOrderStatus.DRAFT:
        raise HTTPException(status_code=400, detail="لا يمكن إلغاء أمر شراء تم استلامه بالفعل")
    po.status = PurchaseOrderStatus.CANCELLED
    record_audit_event(
        db, actor_id=current_user.id, action="purchases.order.cancel", entity_type="purchase_order", entity_id=po.id, branch_id=po.branch_id
    )
    db.commit()
    db.refresh(po)
    return po


# ---------------------------------------------------------------------------
# مرتجعات المشتريات
# ---------------------------------------------------------------------------


@router.post("/returns", response_model=PurchaseReturnOut, status_code=201)
def create_purchase_return(
    payload: PurchaseReturnCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("purchases.create")),
):
    """مرتجع شراء: ينقص المخزون فعليًا وينقص رصيد ذمم المورد الدائنة."""
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)
    supplier = db.query(Supplier).filter(Supplier.id == payload.supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="المورد غير موجود")

    from app.models.branch import Warehouse

    warehouse = db.query(Warehouse).filter(Warehouse.id == payload.warehouse_id).first()
    branch_id = warehouse.branch_id

    total = Decimal("0")
    items = []
    for item in payload.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="أحد المنتجات غير موجود")
        line_total = item.quantity * item.unit_cost
        total += line_total
        items.append(PurchaseReturnItem(product_id=item.product_id, quantity=item.quantity, unit_cost=item.unit_cost, total=line_total, reason=item.reason))

    def _create():
        number = generate_with_retry(db, model=PurchaseReturn, prefix="PRET", branch_code=_branch_code(db, branch_id))
        pr = PurchaseReturn(
            number=number,
            purchase_order_id=payload.purchase_order_id,
            branch_id=branch_id,
            warehouse_id=payload.warehouse_id,
            supplier_id=payload.supplier_id,
            created_by_id=current_user.id,
            status=PurchaseReturnStatus.CONFIRMED,
            total=total,
            reason=payload.reason,
            items=items,
        )
        db.add(pr)
        db.flush()

        for item in payload.items:
            apply_stock_movement(
                db,
                product_id=item.product_id,
                warehouse_id=payload.warehouse_id,
                movement_type=StockMovementType.RETURN_OUT,
                quantity=item.quantity,
                ref_type="purchase_return",
                ref_id=pr.id,
                created_by_id=current_user.id,
            )

        create_journal_entry(
            db,
            memo=f"مرتجع شراء {pr.number}",
            lines=[
                {"account_code": ACCOUNT_PAYABLE, "debit": total, "credit": Decimal("0")},
                {"account_code": ACCOUNT_INVENTORY, "debit": Decimal("0"), "credit": total},
            ],
            ref_type="purchase_return",
            ref_id=pr.id,
            branch_id=branch_id,
            created_by_id=current_user.id,
        )
        supplier.balance = (supplier.balance or Decimal("0")) - total

        record_audit_event(
            db, actor_id=current_user.id, action="purchases.return.create", entity_type="purchase_return", entity_id=pr.id, branch_id=branch_id
        )
        db.commit()
        db.refresh(pr)
        return pr

    return run_with_number_retry(db, _create)


@router.get("/returns", response_model=list[PurchaseReturnOut])
def list_purchase_returns(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(PurchaseReturn)
    if effective_branch:
        query = query.filter(PurchaseReturn.branch_id == effective_branch)
    return query.order_by(PurchaseReturn.created_at.desc()).limit(100).all()


@router.get("/returns/{return_id}", response_model=PurchaseReturnOut)
def get_purchase_return(
    return_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """تفاصيل مرتجع شراء واحد (بما فيها كل أصنافه) - تُستخدم لعرض تفاصيل المرتجع بالواجهة."""
    pr = db.query(PurchaseReturn).filter(PurchaseReturn.id == return_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="المرتجع غير موجود")
    assert_branch_allowed(pr.branch_id, current_user)
    return pr

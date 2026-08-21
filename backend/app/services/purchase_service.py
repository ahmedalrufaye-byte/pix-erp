from decimal import Decimal

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.purchase import PurchaseOrder, PurchaseOrderStatus
from app.models.supplier import Supplier
from app.models.inventory import StockMovementType
from app.services.inventory_service import apply_stock_movement, apply_weighted_average_cost
from app.services.accounting_service import create_journal_entry
from app.services import account_codes as AC

ACCOUNT_INVENTORY = AC.INVENTORY
ACCOUNT_PAYABLE = AC.PAYABLES


def receive_purchase_order(db: Session, *, purchase_order: PurchaseOrder, received_by_id) -> PurchaseOrder:
    """
    استلام أمر شراء بالكامل:
    1) لكل صنف: حركة مخزون PURCHASE_IN + تحديث cost_price بالمتوسط المرجّح.
    2) قيد محاسبي: من حـ/المخزون، إلى حـ/الموردون (ذمم دائنة).
    3) زيادة رصيد المورد (ذمم دائنة عليه).
    لا يعمل commit - جزء من معاملة الـ endpoint المستدعي.
    """
    if purchase_order.status != PurchaseOrderStatus.DRAFT:
        raise HTTPException(status_code=400, detail="لا يمكن استلام أمر شراء تم استلامه أو إلغاؤه مسبقًا")

    for item in purchase_order.items:
        # الترتيب هنا حرج: نحسب المتوسط المرجّح *قبل* تحديث المخزون فعليًا - وإلا الكمية
        # الواردة تُحتسب مرتين وينتج سعر تكلفة أقل من الصحيح (خلل كان موجودًا فعليًا، مُصلَح الآن)
        apply_weighted_average_cost(
            db,
            product_id=item.product_id,
            incoming_quantity=item.quantity,
            incoming_unit_cost=item.unit_cost,
        )
        apply_stock_movement(
            db,
            product_id=item.product_id,
            warehouse_id=purchase_order.warehouse_id,
            movement_type=StockMovementType.PURCHASE_IN,
            quantity=item.quantity,
            unit_cost=item.unit_cost,
            ref_type="purchase_order",
            ref_id=purchase_order.id,
            created_by_id=received_by_id,
        )

    create_journal_entry(
        db,
        memo=f"استلام أمر شراء {purchase_order.number}",
        lines=[
            {"account_code": ACCOUNT_INVENTORY, "debit": purchase_order.total, "credit": Decimal("0")},
            {"account_code": ACCOUNT_PAYABLE, "debit": Decimal("0"), "credit": purchase_order.total},
        ],
        ref_type="purchase_order",
        ref_id=purchase_order.id,
        branch_id=purchase_order.branch_id,
        created_by_id=received_by_id,
    )

    supplier = db.query(Supplier).filter(Supplier.id == purchase_order.supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="المورد غير موجود")
    supplier.balance = (supplier.balance or Decimal("0")) + purchase_order.total

    from datetime import datetime, timezone

    purchase_order.status = PurchaseOrderStatus.RECEIVED
    purchase_order.received_at = datetime.now(timezone.utc)
    db.flush()
    return purchase_order

from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.inventory import StockMovementType, StockLevel, StockMovement, IN_TYPES
from app.models.branch import Warehouse
from app.models.product import Product
from app.models.role import RoleName
from app.schemas.inventory import StockMovementCreate, StockMovementOut, StockLevelOut, StockCountRequest
from app.api.deps import require_roles, get_current_user, assert_warehouse_allowed
from app.models.user import User
from app.services.inventory_service import apply_stock_movement
from app.services.audit_service import record_audit_event
from app.services.notification_service import notify
from app.models.audit import NotificationType

router = APIRouter(prefix="/inventory", tags=["المخزون"])


@router.get("/levels", response_model=list[StockLevelOut])
def list_stock_levels(
    warehouse_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assert_warehouse_allowed(db, warehouse_id, current_user)
    return db.query(StockLevel).filter(StockLevel.warehouse_id == warehouse_id).all()


@router.post("/movements", response_model=StockMovementOut, status_code=201)
def create_movement(
    payload: StockMovementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.WAREHOUSE_EMPLOYEE)
    ),
):
    """
    تسجيل حركة مخزون يدوية واحدة (إدخال من مشتريات يدويًا، تسوية، إتلاف...).
    حركات البيع والمشتريات والتحويلات تُنشأ تلقائيًا من endpoints المختصة وليس من هنا.
    """
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)

    movement = apply_stock_movement(
        db,
        product_id=payload.product_id,
        warehouse_id=payload.warehouse_id,
        movement_type=payload.type,
        quantity=payload.quantity,
        unit_cost=payload.unit_cost,
        ref_type="manual",
        created_by_id=current_user.id,
    )
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="inventory.movement.create",
        entity_type="stock_movement",
        entity_id=movement.id,
        branch_id=db.get(Warehouse, payload.warehouse_id).branch_id,
    )

    _check_low_stock_alert(db, product_id=payload.product_id, warehouse_id=payload.warehouse_id)

    db.commit()
    db.refresh(movement)
    return movement


def _check_low_stock_alert(db: Session, *, product_id, warehouse_id) -> None:
    """ينشئ إشعار مخزون منخفض إن نزل الرصيد تحت حد إعادة الطلب (reorder_point) للمنتج."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product or not product.reorder_point:
        return
    level = (
        db.query(StockLevel)
        .filter(StockLevel.product_id == product_id, StockLevel.warehouse_id == warehouse_id)
        .first()
    )
    if level and level.quantity <= product.reorder_point:
        warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
        notify(
            db,
            title=f"مخزون منخفض: {product.name}",
            body=f"الرصيد الحالي ({level.quantity}) وصل لحد إعادة الطلب أو أقل في {warehouse.name if warehouse else ''}",
            branch_id=warehouse.branch_id if warehouse else None,
            type=NotificationType.LOW_STOCK,
            ref_type="product",
            ref_id=product_id,
        )


@router.get("/movements", response_model=list[StockMovementOut])
def list_movements(
    warehouse_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assert_warehouse_allowed(db, warehouse_id, current_user)
    return (
        db.query(StockMovement)
        .filter(StockMovement.warehouse_id == warehouse_id)
        .order_by(StockMovement.created_at.desc())
        .limit(100)
        .all()
    )


@router.get("/alerts")
def list_low_stock_alerts(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """قائمة الأصناف التي وصلت أو تجاوزت حد إعادة الطلب، ضمن نطاق فرع المستخدم."""
    from app.api.deps import resolve_branch_scope

    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(StockLevel).join(Product).filter(Product.reorder_point > 0)
    if effective_branch:
        query = query.join(Warehouse, StockLevel.warehouse_id == Warehouse.id).filter(Warehouse.branch_id == effective_branch)

    results = []
    for level in query.all():
        product = db.query(Product).filter(Product.id == level.product_id).first()
        if product and level.quantity <= product.reorder_point:
            results.append(
                {
                    "product_id": product.id,
                    "product_name": product.name,
                    "warehouse_id": level.warehouse_id,
                    "quantity": level.quantity,
                    "reorder_point": product.reorder_point,
                }
            )
    return results


@router.post("/count", response_model=list[StockMovementOut])
def submit_stock_count(
    payload: StockCountRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.WAREHOUSE_EMPLOYEE)
    ),
):
    """
    اعتماد جرد: لكل صنف تتم مقارنة الكمية المعدودة بالرصيد الحالي في النظام،
    وتُنشأ تسوية تلقائية (ADJUSTMENT_IN أو ADJUSTMENT_OUT) للفرق فقط.
    """
    assert_warehouse_allowed(db, payload.warehouse_id, current_user)

    results = []
    for line in payload.lines:
        level = (
            db.query(StockLevel)
            .filter(StockLevel.product_id == line.product_id, StockLevel.warehouse_id == payload.warehouse_id)
            .first()
        )
        system_qty = level.quantity if level else Decimal("0")
        diff = line.counted_quantity - system_qty

        if diff == 0:
            continue

        movement_type = StockMovementType.ADJUSTMENT_IN if diff > 0 else StockMovementType.ADJUSTMENT_OUT
        movement = apply_stock_movement(
            db,
            product_id=line.product_id,
            warehouse_id=payload.warehouse_id,
            movement_type=movement_type,
            quantity=abs(diff),
            ref_type="count",
            created_by_id=current_user.id,
            allow_negative=True,
        )
        results.append(movement)

    if results:
        record_audit_event(
            db,
            actor_id=current_user.id,
            action="inventory.count.submit",
            entity_type="warehouse",
            entity_id=payload.warehouse_id,
            branch_id=db.get(Warehouse, payload.warehouse_id).branch_id,
            changes={"adjustments_count": len(results)},
        )

    db.commit()
    for m in results:
        db.refresh(m)
    return results

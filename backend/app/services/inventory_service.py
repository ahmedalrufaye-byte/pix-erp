from decimal import Decimal

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.inventory import StockLevel, StockMovement, StockMovementType, IN_TYPES
from app.models.product import Product


def get_or_create_stock_level(db: Session, product_id, warehouse_id) -> StockLevel:
    """
    مهم جدًا: نستخدم with_for_update() هنا - يقفل صف StockLevel فعليًا بقاعدة البيانات
    حتى تنتهي المعاملة الحالية (commit/rollback). بدون هذا القفل، معاملتان متزامنتان
    (مثلاً موظفان يبيعان نفس الصنف بنفس اللحظة) يقدران يقرآن نفس الرصيد القديم معًا،
    فيتحقق كل واحد من الكفاية بناءً على قراءته الخاصة، وتكتب الثانية فوق الأولى بدل
    الطرح التراكمي الصحيح - ينتج بيع كمية أكبر من الرصيد الفعلي فعليًا (خلل تزامن حقيقي
    كان موجودًا، مُصلَح هنا). مع القفل، المعاملة الثانية تنتظر حتى تنتهي الأولى وتقرأ
    الرصيد الصحيح المُحدَّث بعدها مباشرة - النتيجة: تسلسل آمن (Serialized)، صفر تعارض.

    ملاحظة: لا تُستخدم هذي الدالة خارج معاملة نشطة (transaction) تنتهي بـcommit قريب،
    وإلا القفل يبقى ممسوكًا لفترة أطول من اللازم ويبطّئ بقية العمليات على نفس المنتج/المخزن.
    """
    level = (
        db.query(StockLevel)
        .filter(StockLevel.product_id == product_id, StockLevel.warehouse_id == warehouse_id)
        .with_for_update()
        .first()
    )
    if not level:
        level = StockLevel(product_id=product_id, warehouse_id=warehouse_id, quantity=Decimal("0"))
        db.add(level)
        db.flush()
        # الصف المُنشَأ حديثًا يُقفَل تلقائيًا لصاحب المعاملة الحالية حتى commit (سلوك INSERT العادي)
    return level


def apply_stock_movement(
    db: Session,
    *,
    product_id,
    warehouse_id,
    movement_type: StockMovementType,
    quantity: Decimal,
    unit_cost: Decimal = Decimal("0"),
    ref_type: str | None = None,
    ref_id=None,
    created_by_id=None,
    allow_negative: bool = False,
) -> StockMovement:
    """
    نقطة الدخول الوحيدة لأي تغيير في المخزون.
    تُحدّث StockLevel وتُنشئ سجل StockMovement (Stock Ledger) بشكل ذري.
    """
    if quantity <= 0:
        raise HTTPException(status_code=400, detail="الكمية يجب أن تكون أكبر من صفر")

    level = get_or_create_stock_level(db, product_id, warehouse_id)
    balance_before = level.quantity

    is_in = movement_type in IN_TYPES
    if is_in:
        level.quantity = balance_before + quantity
    else:
        if not allow_negative and balance_before < quantity:
            raise HTTPException(
                status_code=400,
                detail=f"الكمية المطلوبة ({quantity}) أكبر من الرصيد المتاح ({balance_before}) في هذا المخزن",
            )
        level.quantity = balance_before - quantity

    movement = StockMovement(
        product_id=product_id,
        warehouse_id=warehouse_id,
        type=movement_type,
        quantity=quantity,
        unit_cost=unit_cost,
        balance_before=balance_before,
        balance_after=level.quantity,
        ref_type=ref_type,
        ref_id=ref_id,
        created_by_id=created_by_id,
    )
    db.add(movement)
    db.flush()
    return movement


def apply_weighted_average_cost(db: Session, *, product_id, incoming_quantity: Decimal, incoming_unit_cost: Decimal) -> Decimal:
    """
    يحدّث cost_price للمنتج بطريقة المتوسط المرجّح (Weighted Average) عند استلام كمية جديدة
    من المشتريات، بدل استبدال السعر بآخر سعر شراء فقط (وهو ما كان يحصل سابقًا).

    الصيغة: التكلفة الجديدة = (رصيد قديم × تكلفة قديمة + كمية واردة × تكلفة واردة) / (رصيد قديم + كمية واردة)
    نعتمد إجمالي الرصيد الحالي عبر كل المخازن كأساس (المنتج له سعر تكلفة واحد على مستوى الشركة، متوافق
    مع أن دليل الحسابات ودفتر الأستاذ موحّدان للشركة).

    مهم جدًا: هذه الدالة يجب أن تُستدعى دومًا قبل apply_stock_movement (وليس بعدها) - القراءة
    هنا تعتمد على أن StockLevel.quantity الحالي بقاعدة البيانات يمثّل الرصيد *قبل* هذه الحركة
    تحديدًا. استدعاؤها بعد apply_stock_movement يعني أن الكمية الواردة تُحتسب مرتين (مرة ضمنيًا
    برصيد "قبل" المتضخّم، ومرة صراحة بالصيغة) وينتج سعر تكلفة أقل من الصحيح بشكل ممنهج - هذا
    كان خللاً فعليًا مُصلَحًا هنا (كان يُستدعى بعد apply_stock_movement بـpurchase_service.py).
    """
    if incoming_quantity <= 0:
        raise HTTPException(status_code=400, detail="الكمية الواردة يجب أن تكون أكبر من صفر")

    # نفس مبدأ القفل بـget_or_create_stock_level تمامًا - المنتج نفسه (cost_price) يُقرأ
    # ويُكتب هنا، فمعرّض لنفس خطر التزامن لو استلمنا نفس المنتج بمعاملتين متزامنتين
    product = db.query(Product).filter(Product.id == product_id).with_for_update().first()
    if not product:
        raise HTTPException(status_code=404, detail="المنتج غير موجود")

    current_total_qty = (
        db.query(StockLevel)
        .filter(StockLevel.product_id == product_id)
        .with_entities(StockLevel.quantity)
        .all()
    )
    total_qty_before = sum((q[0] for q in current_total_qty), Decimal("0"))
    old_cost = product.cost_price or Decimal("0")

    if total_qty_before <= 0:
        new_cost = incoming_unit_cost
    else:
        new_cost = (
            (total_qty_before * old_cost) + (incoming_quantity * incoming_unit_cost)
        ) / (total_qty_before + incoming_quantity)

    product.cost_price = new_cost.quantize(Decimal("0.01"))
    db.flush()
    return product.cost_price
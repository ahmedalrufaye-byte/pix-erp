from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.product import Product
from app.models.role import RoleName
from app.schemas.product import ProductCreate, ProductOutFull, ProductOutSales
from app.api.deps import require_roles, get_current_user, can_view_cost_price
from app.models.user import User

router = APIRouter(prefix="/products", tags=["المنتجات"])


@router.get("")
def list_products(
    search: str | None = Query(None, description="بحث بالاسم أو الكود SKU أو الباركود"),
    category_id: str | None = Query(None, description="فلترة بتصنيف معيّن - أساس الإدخال المخزني بالتصنيف"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    show_cost: bool = Depends(can_view_cost_price),
):
    query = db.query(Product)
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.sku.ilike(f"%{search}%"),
                Product.barcode == search,
            )
        )
    products = query.filter(Product.is_active.is_(True)).all()

    # حماية سعر التكلفة: موظف المبيعات ومدير الفرع لا يريان cost_price أو الهامش أبدًا
    if show_cost:
        return [ProductOutFull.model_validate(p) for p in products]
    return [ProductOutSales.model_validate(p) for p in products]


@router.post("", response_model=ProductOutFull, status_code=201)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _=Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.WAREHOUSE_EMPLOYEE)
    ),
):
    if db.query(Product).filter(Product.sku == payload.sku).first():
        raise HTTPException(status_code=409, detail="كود المنتج SKU مستخدم بالفعل")
    if payload.barcode and db.query(Product).filter(Product.barcode == payload.barcode).first():
        raise HTTPException(status_code=409, detail="الباركود مستخدم بالفعل")

    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

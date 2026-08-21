from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.product import Category, Unit, Product
from app.models.role import RoleName
from app.schemas.category import CategoryCreate, CategoryOut, UnitCreate, UnitOut
from app.api.deps import require_roles, get_current_user

router = APIRouter(tags=["التصنيفات والوحدات"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), _=Depends(get_current_user)):
    """قائمة كل التصنيفات (رئيسية وفرعية). الإدخال المخزني وشاشة اختيار المنتج تعتمدان عليها."""
    return db.query(Category).all()


@router.get("/categories/{category_id}/product-count")
def category_product_count(category_id: str, db: Session = Depends(get_db), _=Depends(get_current_user)):
    """عدد المنتجات النشطة في تصنيف معيّن - يُستخدم لعرض عداد سريع في شاشة اختيار التصنيف"""
    count = db.query(Product).filter(Product.category_id == category_id, Product.is_active.is_(True)).count()
    return {"category_id": category_id, "product_count": count}


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.WAREHOUSE_EMPLOYEE)),
):
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("/units", response_model=list[UnitOut])
def list_units(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Unit).all()


@router.post("/units", response_model=UnitOut, status_code=201)
def create_unit(
    payload: UnitCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.WAREHOUSE_EMPLOYEE)),
):
    unit = Unit(**payload.model_dump())
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit

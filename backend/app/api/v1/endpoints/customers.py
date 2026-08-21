from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.customer import Customer
from app.models.role import RoleName
from app.schemas.customer import CustomerCreate, CustomerOut
from app.api.deps import require_roles, get_current_user
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/customers", tags=["العملاء"])


@router.get("", response_model=list[CustomerOut])
def list_customers(db: Session = Depends(get_db), _=Depends(get_current_user)):
    """
    قائمة العملاء - غير مقيّدة بفرع عمدًا: العميل قد يشتري من أكثر من فرع، وذمّته
    (balance) واحدة موحّدة على مستوى الشركة، بنفس منطق دليل الحسابات الموحّد.
    """
    return db.query(Customer).order_by(Customer.name).all()


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.BRANCH_MANAGER, RoleName.SALES_EMPLOYEE)
    ),
):
    """
    إنشاء عميل جديد - متاح لموظف المبيعات أيضًا (وليس فقط الإدارة) لأنه غالبًا من يسجّل
    عميلًا جديدًا لحظة أول عملية بيع له.
    """
    customer = Customer(**payload.model_dump())
    db.add(customer)
    db.flush()
    record_audit_event(
        db, actor_id=current_user.id, action="customer.create", entity_type="customer", entity_id=customer.id
    )
    db.commit()
    db.refresh(customer)
    return customer


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: str, db: Session = Depends(get_db), _=Depends(get_current_user)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="العميل غير موجود")
    return customer

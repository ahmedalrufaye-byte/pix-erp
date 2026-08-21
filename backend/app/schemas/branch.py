import uuid
from typing import Optional
from pydantic import BaseModel


class BranchCreate(BaseModel):
    name: str
    code: str
    address: Optional[str] = None
    governorate: Optional[str] = None
    phone: Optional[str] = None
    is_headquarters: bool = False


class BranchOut(BranchCreate):
    id: uuid.UUID
    is_active: bool

    class Config:
        from_attributes = True


class WarehouseCreate(BaseModel):
    branch_id: uuid.UUID
    name: str
    is_default: bool = True


class WarehouseOut(WarehouseCreate):
    id: uuid.UUID
    is_active: bool

    class Config:
        from_attributes = True

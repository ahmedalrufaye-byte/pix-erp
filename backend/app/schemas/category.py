import uuid
from typing import Optional
from pydantic import BaseModel


class CategoryCreate(BaseModel):
    name: str
    parent_id: Optional[uuid.UUID] = None


class CategoryOut(CategoryCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class UnitCreate(BaseModel):
    name: str


class UnitOut(UnitCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True

import uuid
from pydantic import BaseModel


class PermissionOut(BaseModel):
    code: str
    description: str | None

    class Config:
        from_attributes = True


class RoleOut(BaseModel):
    name: str  # قيمة RoleName النصية، مثل "SALES_EMPLOYEE"
    label_ar: str
    permissions: list[PermissionOut]

    class Config:
        from_attributes = True

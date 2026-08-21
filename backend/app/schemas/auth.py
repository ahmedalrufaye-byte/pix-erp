import uuid
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class LoginRequest(BaseModel):
    # يسمح بتسجيل الدخول عبر البريد أو الهاتف
    identifier: str = Field(..., description="البريد الإلكتروني أو رقم الهاتف")
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserCreate(BaseModel):
    full_name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: str = Field(..., min_length=6)
    role_name: str  # e.g. "SALES_EMPLOYEE"
    branch_id: Optional[uuid.UUID] = None


class UserOut(BaseModel):
    id: uuid.UUID
    full_name: str
    email: Optional[str]
    phone: Optional[str]
    role_name: str
    branch_id: Optional[uuid.UUID]
    is_active: bool

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """تحديث بيانات مستخدم (الاسم/البريد/الهاتف/الدور/الفرع/التفعيل) - بدون كلمة المرور.
    كل الحقول اختيارية: يُرسَل فقط ما يريد المستخدم تغييره."""
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    role_name: Optional[str] = None
    branch_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None


class ChangePasswordRequest(BaseModel):
    """يستخدمها المستخدم لتغيير كلمة مروره الخاصة - يتطلب معرفة كلمة المرور الحالية."""
    current_password: str
    new_password: str = Field(..., min_length=6)


class AdminResetPasswordRequest(BaseModel):
    """يستخدمها الأدمن/المدير لإعادة تعيين كلمة مرور مستخدم آخر بدون معرفة القديمة."""
    new_password: str = Field(..., min_length=6)

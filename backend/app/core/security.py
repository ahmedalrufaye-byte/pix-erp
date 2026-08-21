"""
تشفير كلمات المرور والتوكنات (JWT).

ملاحظة مهمة: نستخدم مكتبة bcrypt مباشرة بدل passlib.CryptContext. السبب: passlib==1.7.4
(آخر إصدار منها، متوقف الصيانة منذ 2020) يحاول قراءة bcrypt.__about__.__version__ عند أول
استخدام، وهذا الخاصية أُزيلت من مكتبة bcrypt الحديثة (4.1+، 2023 فصاعدًا) - ما يسبب إما تحذير
مزعج بالسجلات أو فشل فعلي بتشفير/التحقق من كلمة المرور حسب توافق النسخ المثبتة فعليًا.
استخدام bcrypt مباشرة يتفادى هذا التوافق الهش تمامًا.
"""
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import jwt

from app.core.config import settings

# bcrypt يقتصر فعليًا على أول 72 بايت من كلمة المرور - هذا حد المكتبة نفسها وليس خيارًا هنا
_BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        password_bytes = plain_password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
        return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        # هاش تالف/بصيغة غير متوافقة (مثلاً بيانات قديمة من passlib) - رفض بدل انهيار الطلب
        return False


def create_access_token(data: dict[str, Any]) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: dict[str, Any]) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """يفك تشفير التوكن ويتحقق من صلاحيته. يرمي JWTError إن كان غير صالح/منتهي."""
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])

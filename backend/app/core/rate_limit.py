"""
تحديد معدل الطلبات (Rate Limiting) بسيط عبر Redis - مصمم لحماية /auth/login
من هجمات تخمين كلمة المرور (brute force).

الآلية: عداد لكل مفتاح (IP + معرّف الدخول) بنافذة زمنية ثابتة، عبر INCR + EXPIRE الذرّيين.
إن فشل الاتصال بـ Redis نفسه (مثلاً بيئة تطوير محلية بدون Redis)، لا نمنع تسجيل الدخول -
حماية توفر الخدمة أهم من تعطيل الدخول بالكامل بسبب مكوّن ثانوي.
"""
from fastapi import HTTPException, Request

from app.core.redis_client import redis_client


def enforce_rate_limit(request: Request, identifier: str, *, max_attempts: int = 5, window_seconds: int = 300) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:login:{client_ip}:{identifier.lower()}"

    try:
        current = redis_client.incr(key)
        if current == 1:
            redis_client.expire(key, window_seconds)
        ttl = redis_client.ttl(key)
    except Exception:
        # Redis غير متاح - لا نعطّل تسجيل الدخول، فقط نتجاوز الفحص
        return

    if current > max_attempts:
        minutes = max(1, (ttl or window_seconds) // 60)
        raise HTTPException(
            status_code=429,
            detail=f"محاولات دخول كثيرة جدًا. حاول مرة أخرى بعد {minutes} دقيقة تقريبًا",
        )


def clear_rate_limit(request: Request, identifier: str) -> None:
    """يُستدعى بعد نجاح تسجيل الدخول لمسح العداد فورًا بدل انتظار انتهاء النافذة."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:login:{client_ip}:{identifier.lower()}"
    try:
        redis_client.delete(key)
    except Exception:
        pass

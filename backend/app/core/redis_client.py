"""عميل Redis مشترك - يُستخدم لتحديد معدل الطلبات (rate limiting) والتخزين المؤقت لاحقًا."""
import redis

from app.core.config import settings

redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

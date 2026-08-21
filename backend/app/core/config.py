from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    إعدادات النظام العامة - تُقرأ من متغيرات البيئة (.env)
    """

    # عام
    APP_NAME: str = "نظام إدارة الشركة"
    ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # قاعدة البيانات
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/erp_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # الأمان / JWT
    JWT_SECRET_KEY: str = "change-this-to-a-long-random-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 12  # 12 ساعة
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # العملة الافتراضية
    DEFAULT_CURRENCY: str = "IQD"

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

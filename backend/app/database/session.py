from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependency تُستخدم في مسارات FastAPI للحصول على جلسة قاعدة بيانات لكل طلب.
    عند أي استثناء غير مُعالَج داخل المسار، يتم عمل rollback صريح قبل إغلاق الجلسة
    لضمان عدم بقاء transaction معلّقة أو نصف منفّذة على الاتصال.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

from app.models.audit import Notification, NotificationType


def notify(
    db,
    *,
    title: str,
    body: str | None = None,
    user_id=None,
    branch_id=None,
    type: str = NotificationType.GENERAL,
    ref_type: str | None = None,
    ref_id=None,
) -> Notification:
    """
    ينشئ إشعارًا داخل النظام. user_id فارغ = إشعار عام يظهر للإدارة المركزية
    (يُفلتَر عرضه في الـ endpoint حسب دور المستخدم الحالي، وليس هنا).
    لا يعمل commit بنفسه - جزء من نفس معاملة العملية المُطلِقة للإشعار.
    """
    n = Notification(
        user_id=user_id,
        branch_id=branch_id,
        type=type,
        title=title,
        body=body,
        ref_type=ref_type,
        ref_id=ref_id,
    )
    db.add(n)
    db.flush()
    return n

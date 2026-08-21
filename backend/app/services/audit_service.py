from app.models.audit import AuditLog


def record_audit_event(
    db,
    *,
    actor_id=None,
    action: str,
    entity_type: str,
    entity_id=None,
    branch_id=None,
    ip_address: str | None = None,
    device_info: str | None = None,
    changes: dict | None = None,
) -> AuditLog:
    """
    يسجّل حدثًا في سجل التدقيق. لا يعمل commit بنفسه عمدًا - يُترك ذلك للمسار الذي
    يستدعيه ليكون جزءًا من نفس المعاملة الذرية مع العملية الأصلية (كلاهما ينجح أو يفشل معًا).
    """
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        branch_id=branch_id,
        ip_address=ip_address,
        device_info=device_info,
        changes=changes,
    )
    db.add(entry)
    db.flush()
    return entry

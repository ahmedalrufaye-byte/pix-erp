import uuid
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: uuid.UUID
    actor_id: Optional[uuid.UUID]
    action: str
    entity_type: str
    entity_id: Optional[uuid.UUID]
    branch_id: Optional[uuid.UUID]
    ip_address: Optional[str]
    changes: Optional[Any]
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationOut(BaseModel):
    id: uuid.UUID
    type: str
    title: str
    body: Optional[str]
    is_read: str
    created_at: datetime

    class Config:
        from_attributes = True

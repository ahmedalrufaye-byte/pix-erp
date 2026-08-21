import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.approval import ApprovalStatus


class ApprovalRequestOut(BaseModel):
    id: uuid.UUID
    kind: str
    ref_type: str
    ref_id: uuid.UUID
    branch_id: Optional[uuid.UUID]
    requested_by_id: uuid.UUID
    decided_by_id: Optional[uuid.UUID]
    status: ApprovalStatus
    amount: Optional[Decimal]
    reason: Optional[str]
    created_at: datetime
    decided_at: Optional[datetime]

    class Config:
        from_attributes = True


class ApprovalDecisionRequest(BaseModel):
    approve: bool
    reason: Optional[str] = None

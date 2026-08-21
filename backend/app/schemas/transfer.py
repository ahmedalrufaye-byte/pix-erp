import uuid
from decimal import Decimal
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.models.transfer import TransferStatus


class BranchTransferItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: Decimal


class BranchTransferCreate(BaseModel):
    from_branch_id: uuid.UUID
    from_warehouse_id: uuid.UUID
    to_branch_id: uuid.UUID
    to_warehouse_id: uuid.UUID
    note: Optional[str] = None
    items: list[BranchTransferItemCreate]


class BranchTransferItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    quantity: Decimal

    class Config:
        from_attributes = True


class BranchTransferOut(BaseModel):
    id: uuid.UUID
    number: str
    from_branch_id: uuid.UUID
    from_warehouse_id: uuid.UUID
    to_branch_id: uuid.UUID
    to_warehouse_id: uuid.UUID
    status: TransferStatus
    note: Optional[str]
    rejection_reason: Optional[str]
    created_at: datetime
    approved_at: Optional[datetime]
    shipped_at: Optional[datetime]
    received_at: Optional[datetime]
    items: list[BranchTransferItemOut]

    class Config:
        from_attributes = True


class TransferRejectRequest(BaseModel):
    reason: str

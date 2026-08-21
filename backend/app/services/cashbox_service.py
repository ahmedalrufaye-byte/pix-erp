from decimal import Decimal

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.cashbox import Cashbox, CashTransaction, CashTransactionType, IN_CASH_TYPES


def get_or_create_cashbox(db: Session, branch_id) -> Cashbox:
    box = db.query(Cashbox).filter(Cashbox.branch_id == branch_id).first()
    if not box:
        box = Cashbox(branch_id=branch_id, balance=Decimal("0"))
        db.add(box)
        db.flush()
    return box


def apply_cash_transaction(
    db: Session,
    *,
    branch_id,
    type: CashTransactionType,
    amount: Decimal,
    memo: str | None = None,
    ref_type: str | None = None,
    ref_id=None,
    created_by_id=None,
    allow_negative: bool = False,
) -> CashTransaction:
    """نقطة الدخول الوحيدة لأي تغيير برصيد صندوق فرع - بنفس نمط apply_stock_movement."""
    if amount <= 0:
        raise HTTPException(status_code=400, detail="المبلغ يجب أن يكون أكبر من صفر")

    box = get_or_create_cashbox(db, branch_id)
    balance_before = box.balance

    if type in IN_CASH_TYPES:
        box.balance = balance_before + amount
    else:
        if not allow_negative and balance_before < amount:
            raise HTTPException(
                status_code=400,
                detail=f"المبلغ المطلوب صرفه ({amount}) أكبر من رصيد الصندوق المتاح ({balance_before})",
            )
        box.balance = balance_before - amount

    tx = CashTransaction(
        cashbox_id=box.id,
        type=type,
        amount=amount,
        balance_before=balance_before,
        balance_after=box.balance,
        memo=memo,
        ref_type=ref_type,
        ref_id=ref_id,
        created_by_id=created_by_id,
    )
    db.add(tx)
    db.flush()
    return tx

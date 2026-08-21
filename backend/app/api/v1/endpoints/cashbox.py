from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.cashbox import Cashbox, CashTransaction, CashTransactionType
from app.models.bank_account import BankAccount
from app.models.accounting import Account, AccountType
from app.models.branch import Branch
from app.models.role import RoleName
from app.schemas.cashbox import CashboxOut, CashTransactionCreate, CashTransactionOut, CashboxTransferCreate
from app.schemas.bank_account import BankAccountCreate, BankAccountOut, BankAccountTransactionCreate
from app.api.deps import require_roles, get_current_user, resolve_branch_scope, assert_branch_allowed
from app.models.user import User
from app.services.cashbox_service import apply_cash_transaction, get_or_create_cashbox
from app.services.audit_service import record_audit_event
from app.services.accounting_service import create_journal_entry
from app.services.expense_pdf_service import build_expense_pdf

router = APIRouter(prefix="/cashbox", tags=["الصندوق"])


@router.get("/balance", response_model=list[CashboxOut])
def get_balances(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """رصيد صندوق فرع المستخدم، أو كل الصناديق للإدارة المركزية (مع إمكانية الفلترة بفرع)."""
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(Cashbox)
    if effective_branch:
        query = query.filter(Cashbox.branch_id == effective_branch)
    return query.all()


@router.post("/transactions", response_model=CashTransactionOut, status_code=201)
def create_transaction(
    payload: CashTransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    """قبض/صرف يدوي (مثل مصروف تشغيلي أو تحصيل ذمم) - غير مرتبط بفاتورة تلقائيًا."""
    assert_branch_allowed(payload.branch_id, current_user)
    if payload.type in {CashTransactionType.TRANSFER_IN, CashTransactionType.TRANSFER_OUT}:
        raise HTTPException(status_code=400, detail="استخدم /cashbox/transfer للتحويل النقدي بين الفروع")

    tx = apply_cash_transaction(
        db,
        branch_id=payload.branch_id,
        type=payload.type,
        amount=payload.amount,
        memo=payload.memo,
        ref_type="manual",
        created_by_id=current_user.id,
    )
    record_audit_event(
        db, actor_id=current_user.id, action="cashbox.transaction.create", entity_type="cash_transaction", entity_id=tx.id, branch_id=payload.branch_id
    )
    db.commit()
    db.refresh(tx)
    return tx


@router.get("/transactions", response_model=list[CashTransactionOut])
def list_transactions(
    branch_id: str | None = Query(None),
    type: CashTransactionType | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(CashTransaction).join(Cashbox, CashTransaction.cashbox_id == Cashbox.id)
    if effective_branch:
        query = query.filter(Cashbox.branch_id == effective_branch)
    if type:
        query = query.filter(CashTransaction.type == type)
    return query.order_by(CashTransaction.created_at.desc()).limit(200).all()


@router.get("/transactions/{transaction_id}/pdf")
def get_transaction_pdf(transaction_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """يولّد PDF لسند قبض أو صرف يدوي - يعيد استخدام نفس قالب سند مصروفات (لون مختلف حسب النوع)."""
    tx = db.query(CashTransaction).filter(CashTransaction.id == transaction_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="الحركة غير موجودة")
    cashbox = db.query(Cashbox).filter(Cashbox.id == tx.cashbox_id).first()
    assert_branch_allowed(cashbox.branch_id, current_user)
    branch = db.query(Branch).filter(Branch.id == cashbox.branch_id).first()

    is_receipt = tx.type == CashTransactionType.RECEIPT
    pdf_bytes = build_expense_pdf(
        company_name="الشركة",
        branch_name=branch.name if branch else "—",
        expense_number=f"{'RCP' if is_receipt else 'PAY'}-{str(tx.id)[:8].upper()}",
        expense_date=tx.created_at.strftime("%Y-%m-%d") if tx.created_at else "—",
        status_label="سند قبض" if is_receipt else "سند صرف يدوي",
        category_name="—",
        description=tx.memo or "",
        supplier_name="",
        cost_center_name="",
        payment_method_label="نقدي",
        document_type="RECEIPT",
        receipt_number="",
        amount=tx.amount,
        created_by_name="",
        approved_by_name="",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{"RCP" if is_receipt else "PAY"}-{str(tx.id)[:8]}.pdf"'},
    )


@router.post("/transfer", status_code=201)
def transfer_between_cashboxes(
    payload: CashboxTransferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    """تحويل نقدي بين صناديق فرعين - متاح للإدارة المركزية فقط."""
    if payload.from_branch_id == payload.to_branch_id:
        raise HTTPException(status_code=400, detail="لا يمكن التحويل لنفس الفرع")

    out_tx = apply_cash_transaction(
        db,
        branch_id=payload.from_branch_id,
        type=CashTransactionType.TRANSFER_OUT,
        amount=payload.amount,
        memo=payload.memo or f"تحويل نقدي إلى فرع آخر",
        ref_type="cashbox_transfer",
        created_by_id=current_user.id,
    )
    in_tx = apply_cash_transaction(
        db,
        branch_id=payload.to_branch_id,
        type=CashTransactionType.TRANSFER_IN,
        amount=payload.amount,
        memo=payload.memo or f"تحويل نقدي من فرع آخر",
        ref_type="cashbox_transfer",
        ref_id=out_tx.id,
        created_by_id=current_user.id,
    )
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="cashbox.transfer",
        entity_type="cash_transaction",
        entity_id=in_tx.id,
        changes={"from_branch_id": str(payload.from_branch_id), "to_branch_id": str(payload.to_branch_id), "amount": str(payload.amount)},
    )
    db.commit()
    return {"from_transaction_id": out_tx.id, "to_transaction_id": in_tx.id, "amount": payload.amount}


# ---------------------------------------------------------------------------
# الحسابات البنكية / الخزائن الإضافية - كيان مرجعي (توثيقي)، بمعزل عن الصندوق
# الفعلي المُرحَّل محاسبيًا (Cashbox) - انظر التعليق بـmodels/bank_account.py
# ---------------------------------------------------------------------------


@router.get("/bank-accounts", response_model=list[BankAccountOut])
def list_bank_accounts(
    branch_id: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    effective_branch = resolve_branch_scope(branch_id, current_user)
    query = db.query(BankAccount).filter(BankAccount.is_active.is_(True))
    if effective_branch:
        query = query.filter(BankAccount.branch_id == effective_branch)
    return query.order_by(BankAccount.name).all()


@router.post("/bank-accounts", response_model=BankAccountOut, status_code=201)
def create_bank_account(
    payload: BankAccountCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT)),
):
    if payload.account_type not in {"BANK", "SAFE"}:
        raise HTTPException(status_code=400, detail="نوع الحساب يجب أن يكون BANK أو SAFE")

    # ننشئ حسابًا فعليًا مستقلاً بدليل الحسابات لكل حساب بنكي/خزينة - ابن جديد تحت
    # "1110" (نفس أب 11101/11102 الحاليين، بدون أي مساس بهما) - هذا ما يتيح تقارير
    # مالية حقيقية لكل حساب بمفرده بدل بقاء الحساب مجرّد سجل توثيقي بلا أثر محاسبي
    parent = db.query(Account).filter(Account.code == "1110").first()
    if not parent:
        raise HTTPException(status_code=500, detail="الحساب الأب 1110 غير موجود - تأكد من تشغيل seed.py")
    last_code = (
        db.query(Account)
        .filter(Account.parent_id == parent.id, Account.code.like("111%"))
        .order_by(Account.code.desc())
        .first()
    )
    next_num = int(last_code.code) + 1 if last_code else 11103
    new_account = Account(code=str(next_num), name=payload.name, type=AccountType.ASSET, parent_id=parent.id, is_postable=True)
    db.add(new_account)
    db.flush()

    account = BankAccount(
        name=payload.name,
        account_type=payload.account_type,
        bank_name=payload.bank_name,
        account_number=payload.account_number,
        branch_id=payload.branch_id,
        notes=payload.notes,
        account_id=new_account.id,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@router.get("/bank-accounts/{account_id}/transactions", response_model=list[CashTransactionOut])
def list_bank_account_transactions(account_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """قائمة حركات حساب بنكي/خزينة محدَّد - لعرض كشف الحساب والتقارير."""
    account = db.query(BankAccount).filter(BankAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="الحساب غير موجود")
    # نعيد استخدام CashTransaction نفسه (ref_type="bank_account", ref_id=account.id) بدل جدول منفصل
    from app.models.cashbox import CashTransaction as _CT
    return db.query(_CT).filter(_CT.ref_type == "bank_account", _CT.ref_id == account.id).order_by(_CT.created_at.desc()).limit(200).all()


@router.post("/bank-accounts/{account_id}/transactions", response_model=CashTransactionOut, status_code=201)
def create_bank_account_transaction(
    account_id: str,
    payload: BankAccountTransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.SUPER_ADMIN, RoleName.GENERAL_MANAGER, RoleName.ACCOUNTANT, RoleName.BRANCH_MANAGER)
    ),
):
    """
    قبض/صرف مباشر على حساب بنكي أو خزينة محدَّد (بعكس /cashbox/transactions العام
    الذي يرحّل لصندوق الفرع 11101) - يرحّل فعليًا على حساب هذا البنك/الخزينة تحديدًا
    بدليل الحسابات، ويحدّث رصيده الحقيقي (balance) مباشرة.
    """
    account = db.query(BankAccount).filter(BankAccount.id == account_id).first()
    if not account or not account.is_active:
        raise HTTPException(status_code=404, detail="الحساب غير موجود")
    if not account.account_id:
        raise HTTPException(status_code=400, detail="هذا الحساب غير مربوط بدليل الحسابات - أعد إنشاءه")
    if account.branch_id:
        assert_branch_allowed(account.branch_id, current_user)
    if payload.type not in {"RECEIPT", "PAYMENT"}:
        raise HTTPException(status_code=400, detail="النوع يجب أن يكون RECEIPT أو PAYMENT")
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="المبلغ يجب أن يكون أكبر من صفر")
    if payload.type == "PAYMENT" and account.balance < payload.amount:
        raise HTTPException(status_code=400, detail="الرصيد غير كافٍ لإتمام عملية الصرف")

    ledger_account = db.query(Account).filter(Account.id == account.account_id).first()
    balance_before = account.balance
    if payload.type == "RECEIPT":
        account.balance = account.balance + payload.amount
    else:
        account.balance = account.balance - payload.amount

    tx = CashTransaction(
        cashbox_id=None,
        type=CashTransactionType.RECEIPT if payload.type == "RECEIPT" else CashTransactionType.PAYMENT,
        amount=payload.amount,
        balance_before=balance_before,
        balance_after=account.balance,
        memo=payload.memo,
        ref_type="bank_account",
        ref_id=account.id,
        created_by_id=current_user.id,
    )
    db.add(tx)
    db.flush()

    # القيد المقابل: "حساب معلّق" (11901) - ممارسة قياسية بأنظمة ERP لأي حركة عامة
    # بدون عميل/مورّد/مصروف محدَّد؛ يراجعها المحاسب لاحقًا ويعيد تصنيفها للحساب الصحيح
    create_journal_entry(
        db,
        memo=payload.memo or ("قبض" if payload.type == "RECEIPT" else "صرف") + f" - {account.name}",
        lines=(
            [
                {"account_code": ledger_account.code, "debit": payload.amount, "credit": Decimal("0")},
                {"account_code": "11901", "debit": Decimal("0"), "credit": payload.amount},
            ]
            if payload.type == "RECEIPT"
            else [
                {"account_code": "11901", "debit": payload.amount, "credit": Decimal("0")},
                {"account_code": ledger_account.code, "debit": Decimal("0"), "credit": payload.amount},
            ]
        ),
        ref_type="bank_account",
        ref_id=account.id,
        branch_id=account.branch_id,
        created_by_id=current_user.id,
    )

    record_audit_event(
        db, actor_id=current_user.id, action="bank_account.transaction", entity_type="bank_account", entity_id=account.id, branch_id=account.branch_id
    )
    db.commit()
    db.refresh(tx)
    return tx

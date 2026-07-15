import uuid
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account
from app.modules.accounts.schemas import AccountIn, AccountPatch
from app.modules.transactions.models import Transaction


def _balances(db: Session, user_id: uuid.UUID) -> dict[uuid.UUID, Decimal]:
    """Delta por cuenta: +ingresos, -gastos, -transferencias salientes, +entrantes."""
    signed = case(
        (Transaction.kind == "income", Transaction.amount),
        else_=-Transaction.amount,
    )
    deltas: dict[uuid.UUID, Decimal] = {}
    rows = db.execute(
        select(Transaction.account_id, func.sum(signed))
        .where(Transaction.user_id == user_id)
        .group_by(Transaction.account_id)
    )
    for account_id, total in rows:
        deltas[account_id] = Decimal(total)
    incoming = db.execute(
        select(
            Transaction.transfer_account_id,
            func.sum(func.coalesce(Transaction.transfer_amount, Transaction.amount)),
        )
        .where(Transaction.user_id == user_id, Transaction.transfer_account_id.is_not(None))
        .group_by(Transaction.transfer_account_id)
    )
    for account_id, total in incoming:
        deltas[account_id] = deltas.get(account_id, Decimal("0")) + Decimal(total)
    return deltas


def _with_balance(account: Account, deltas: dict[uuid.UUID, Decimal]) -> Account:
    account.balance = account.initial_balance + deltas.get(account.id, Decimal("0"))
    return account


def list_accounts(db: Session, user_id: uuid.UUID) -> list[Account]:
    accounts = db.scalars(
        select(Account).where(Account.user_id == user_id).order_by(Account.created_at)
    ).all()
    deltas = _balances(db, user_id)
    return [_with_balance(a, deltas) for a in accounts]


def get_account(db: Session, user_id: uuid.UUID, account_id: uuid.UUID) -> Account:
    account = db.get(Account, account_id)
    if account is None or account.user_id != user_id:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return account


def get_account_with_balance(db: Session, user_id: uuid.UUID, account_id: uuid.UUID) -> Account:
    return _with_balance(get_account(db, user_id, account_id), _balances(db, user_id))


def create_account(db: Session, user_id: uuid.UUID, data: AccountIn) -> Account:
    values = data.model_dump()
    values["currency"] = values["currency"].upper()
    account = Account(user_id=user_id, **values)
    db.add(account)
    db.commit()
    db.refresh(account)
    account.balance = account.initial_balance
    return account


def update_account(
    db: Session, user_id: uuid.UUID, account_id: uuid.UUID, data: AccountPatch
) -> Account:
    account = get_account(db, user_id, account_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return _with_balance(account, _balances(db, user_id))


def delete_account(db: Session, user_id: uuid.UUID, account_id: uuid.UUID) -> None:
    account = get_account(db, user_id, account_id)
    has_transactions = db.scalar(
        select(Transaction.id)
        .where(
            or_(
                Transaction.account_id == account_id,
                Transaction.transfer_account_id == account_id,
            )
        )
        .limit(1)
    )
    if has_transactions:
        raise HTTPException(
            status_code=409,
            detail="La cuenta tiene transacciones; archívala en lugar de borrarla",
        )
    db.delete(account)
    db.commit()

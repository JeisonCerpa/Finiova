import uuid
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account
from app.modules.accounts.schemas import AccountIn, AccountPatch, AdjustIn, NetworthOut
from app.modules.categories.service import get_or_create
from app.modules.loans.models import Loan
from app.modules.transactions.models import Transaction

# categorías de sistema para los ajustes de valor (inversiones, cuadres de efectivo)
ADJUST_CATEGORIES = {"income": "Rendimientos", "expense": "Pérdida de inversión"}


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


def adjust_balance(
    db: Session, user_id: uuid.UUID, account_id: uuid.UUID, data: AdjustIn
) -> Transaction:
    account = get_account(db, user_id, account_id)
    balance = account.initial_balance + _balances(db, user_id).get(account.id, Decimal("0"))
    delta = data.new_balance - balance
    if delta == 0:
        raise HTTPException(status_code=400, detail="El saldo ya es ese valor")
    kind = "income" if delta > 0 else "expense"
    category = get_or_create(db, user_id, ADJUST_CATEGORIES[kind], kind)
    transaction = Transaction(
        user_id=user_id,
        account_id=account.id,
        kind=kind,
        amount=abs(delta),
        currency=account.currency,
        category_id=category.id,
        date=data.date or date.today(),
        description="Ajuste de valor",
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def networth(db: Session, user_id: uuid.UUID) -> list[NetworthOut]:
    # import diferido: loans.service importa este módulo
    from app.modules.loans.service import _paid_capital

    totals: dict[str, dict[str, Decimal]] = {}

    def bucket(currency: str) -> dict[str, Decimal]:
        return totals.setdefault(currency, {"assets": Decimal("0"), "debts": Decimal("0")})

    deltas = _balances(db, user_id)
    for account in db.scalars(select(Account).where(Account.user_id == user_id)):
        balance = account.initial_balance + deltas.get(account.id, Decimal("0"))
        entry = bucket(account.currency)
        if balance >= 0:
            entry["assets"] += balance
        else:
            entry["debts"] += -balance

    paid = _paid_capital(db, user_id)
    loans = db.scalars(select(Loan).where(Loan.user_id == user_id, Loan.is_closed.is_(False)))
    for loan in loans:
        pending = loan.principal - paid.get(loan.id, Decimal("0"))
        entry = bucket(loan.currency)
        # lo que me deben es un activo; lo que debo, una deuda
        if loan.kind == "lent":
            entry["assets"] += pending
        else:
            entry["debts"] += pending

    return [
        NetworthOut(
            currency=currency,
            assets=entry["assets"],
            debts=entry["debts"],
            net=entry["assets"] - entry["debts"],
        )
        for currency, entry in sorted(totals.items())
    ]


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

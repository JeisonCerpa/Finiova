import csv
import io
import uuid
from datetime import date as date_type

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account
from app.modules.accounts.service import get_account
from app.modules.categories.models import Category
from app.modules.categories.service import get_category
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import TransactionIn, TransactionPatch

KIND_LABELS = {"income": "Ingreso", "expense": "Gasto", "transfer": "Transferencia"}


def _validate_category(db: Session, user_id: uuid.UUID, category_id: uuid.UUID, kind: str) -> None:
    category = get_category(db, user_id, category_id)
    if category.kind != kind:
        raise HTTPException(
            status_code=400, detail="La categoría no corresponde al tipo de transacción"
        )


def create_transaction(db: Session, user_id: uuid.UUID, data: TransactionIn) -> Transaction:
    account = get_account(db, user_id, data.account_id)
    values = data.model_dump()
    values["currency"] = account.currency  # la moneda siempre es la de la cuenta origen

    if data.kind == "transfer":
        if data.transfer_account_id is None:
            raise HTTPException(status_code=400, detail="La transferencia requiere cuenta destino")
        if data.transfer_account_id == data.account_id:
            raise HTTPException(status_code=400, detail="Origen y destino deben ser distintos")
        if data.category_id is not None:
            raise HTTPException(status_code=400, detail="Las transferencias no llevan categoría")
        destination = get_account(db, user_id, data.transfer_account_id)
        if destination.currency != account.currency and data.transfer_amount is None:
            raise HTTPException(
                status_code=400,
                detail="Indica el monto recibido: la cuenta destino usa otra moneda",
            )
        if destination.currency == account.currency:
            values["transfer_amount"] = None  # mismo monto, sin conversión
    else:
        if data.transfer_account_id is not None or data.transfer_amount is not None:
            raise HTTPException(
                status_code=400, detail="Solo las transferencias llevan cuenta destino"
            )
        if data.category_id is not None:
            _validate_category(db, user_id, data.category_id, data.kind)

    transaction = Transaction(user_id=user_id, **values)
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def get_transaction(db: Session, user_id: uuid.UUID, transaction_id: uuid.UUID) -> Transaction:
    transaction = db.get(Transaction, transaction_id)
    if transaction is None or transaction.user_id != user_id:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")
    return transaction


def list_transactions(
    db: Session,
    user_id: uuid.UUID,
    account_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    kind: str | None = None,
    date_from: date_type | None = None,
    date_to: date_type | None = None,
    page: int = 1,
    size: int = 50,
) -> tuple[list[Transaction], int]:
    query = select(Transaction).where(Transaction.user_id == user_id)
    if account_id is not None:
        # incluye transferencias recibidas: también son movimientos de la cuenta
        query = query.where(
            (Transaction.account_id == account_id) | (Transaction.transfer_account_id == account_id)
        )
    if category_id is not None:
        query = query.where(Transaction.category_id == category_id)
    if kind is not None:
        query = query.where(Transaction.kind == kind)
    if date_from is not None:
        query = query.where(Transaction.date >= date_from)
    if date_to is not None:
        query = query.where(Transaction.date <= date_to)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.order_by(Transaction.date.desc(), Transaction.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return items, total


def export_csv(
    db: Session,
    user_id: uuid.UUID,
    account_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    kind: str | None = None,
    date_from: date_type | None = None,
    date_to: date_type | None = None,
) -> str:
    # ponytail: tope de 10.000 filas, de sobra para uso personal
    items, _ = list_transactions(
        db, user_id, account_id, category_id, kind, date_from, date_to, page=1, size=10000
    )
    accounts = dict(
        db.execute(select(Account.id, Account.name).where(Account.user_id == user_id)).all()
    )
    categories = dict(
        db.execute(select(Category.id, Category.name).where(Category.user_id == user_id)).all()
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Fecha", "Tipo", "Monto", "Moneda", "Categoría", "Cuenta", "Descripción"])
    for tx in items:
        account = accounts.get(tx.account_id, "")
        if tx.transfer_account_id:
            account = f"{account} → {accounts.get(tx.transfer_account_id, '')}"
        writer.writerow(
            [
                tx.date.isoformat(),
                KIND_LABELS[tx.kind],
                str(tx.amount),
                tx.currency,
                categories.get(tx.category_id, ""),
                account,
                tx.description,
            ]
        )
    return buffer.getvalue()


def update_transaction(
    db: Session, user_id: uuid.UUID, transaction_id: uuid.UUID, data: TransactionPatch
) -> Transaction:
    transaction = get_transaction(db, user_id, transaction_id)
    values = data.model_dump(exclude_unset=True)
    if values.get("category_id") is not None:
        if transaction.kind == "transfer":
            raise HTTPException(status_code=400, detail="Las transferencias no llevan categoría")
        _validate_category(db, user_id, values["category_id"], transaction.kind)
    if values.get("transfer_amount") is not None and transaction.kind != "transfer":
        raise HTTPException(status_code=400, detail="Solo las transferencias llevan monto recibido")
    for field, value in values.items():
        setattr(transaction, field, value)
    db.commit()
    db.refresh(transaction)
    return transaction


def delete_transaction(db: Session, user_id: uuid.UUID, transaction_id: uuid.UUID) -> None:
    db.delete(get_transaction(db, user_id, transaction_id))
    db.commit()

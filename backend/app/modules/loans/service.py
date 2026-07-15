import uuid
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.accounts.service import get_account
from app.modules.loans.models import Loan
from app.modules.loans.schemas import LoanIn, LoanPatch, PaymentIn
from app.modules.transactions.models import Transaction


def _paid_capital(db: Session, user_id: uuid.UUID) -> dict[uuid.UUID, Decimal]:
    rows = db.execute(
        select(
            Transaction.loan_id,
            func.sum(Transaction.amount - func.coalesce(Transaction.interest_amount, 0)),
        )
        .where(Transaction.user_id == user_id, Transaction.loan_id.is_not(None))
        .group_by(Transaction.loan_id)
    )
    return {loan_id: Decimal(total) for loan_id, total in rows}


def _with_pending(loan: Loan, paid: dict[uuid.UUID, Decimal]) -> Loan:
    loan.paid_capital = paid.get(loan.id, Decimal("0"))
    loan.pending = loan.principal - loan.paid_capital
    return loan


def list_loans(db: Session, user_id: uuid.UUID) -> list[Loan]:
    loans = db.scalars(select(Loan).where(Loan.user_id == user_id).order_by(Loan.created_at)).all()
    paid = _paid_capital(db, user_id)
    return [_with_pending(loan, paid) for loan in loans]


def get_loan(db: Session, user_id: uuid.UUID, loan_id: uuid.UUID) -> Loan:
    loan = db.get(Loan, loan_id)
    if loan is None or loan.user_id != user_id:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    return loan


def get_loan_with_pending(db: Session, user_id: uuid.UUID, loan_id: uuid.UUID) -> Loan:
    return _with_pending(get_loan(db, user_id, loan_id), _paid_capital(db, user_id))


def create_loan(db: Session, user_id: uuid.UUID, data: LoanIn) -> Loan:
    values = data.model_dump()
    values["currency"] = values["currency"].upper()
    loan = Loan(user_id=user_id, **values)
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return _with_pending(loan, {})


def update_loan(db: Session, user_id: uuid.UUID, loan_id: uuid.UUID, data: LoanPatch) -> Loan:
    loan = get_loan(db, user_id, loan_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(loan, field, value)
    db.commit()
    db.refresh(loan)
    return _with_pending(loan, _paid_capital(db, user_id))


def delete_loan(db: Session, user_id: uuid.UUID, loan_id: uuid.UUID) -> None:
    loan = get_loan(db, user_id, loan_id)
    has_payments = db.scalar(select(Transaction.id).where(Transaction.loan_id == loan_id).limit(1))
    if has_payments:
        raise HTTPException(
            status_code=409, detail="El préstamo tiene pagos; márcalo como saldado en su lugar"
        )
    db.delete(loan)
    db.commit()


def create_payment(
    db: Session, user_id: uuid.UUID, loan_id: uuid.UUID, data: PaymentIn
) -> Transaction:
    loan = get_loan(db, user_id, loan_id)
    if loan.is_closed:
        raise HTTPException(status_code=400, detail="El préstamo ya está saldado")
    account = get_account(db, user_id, data.account_id)
    if account.currency != loan.currency:
        raise HTTPException(
            status_code=400, detail="La cuenta debe estar en la moneda del préstamo"
        )
    if data.interest_amount is not None and data.interest_amount >= data.amount:
        raise HTTPException(status_code=400, detail="El interés debe ser menor que el pago")

    transaction = Transaction(
        user_id=user_id,
        account_id=account.id,
        # si yo debo, pagar es un gasto; si me deben, recibir el pago es un ingreso
        kind="expense" if loan.kind == "borrowed" else "income",
        amount=data.amount,
        currency=account.currency,
        loan_id=loan.id,
        interest_amount=data.interest_amount,
        date=data.date,
        description=data.description or f"Pago préstamo: {loan.name}",
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction

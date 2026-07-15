import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.loans import service
from app.modules.loans.schemas import LoanIn, LoanOut, LoanPatch, PaymentIn
from app.modules.transactions.schemas import TransactionOut
from app.modules.users.models import User

router = APIRouter(prefix="/loans", tags=["loans"])


@router.get("", response_model=list[LoanOut])
def list_loans(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return service.list_loans(db, user.id)


@router.post("", response_model=LoanOut, status_code=201)
def create_loan(
    data: LoanIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.create_loan(db, user.id, data)


@router.get("/{loan_id}", response_model=LoanOut)
def get_loan(
    loan_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.get_loan_with_pending(db, user.id, loan_id)


@router.patch("/{loan_id}", response_model=LoanOut)
def update_loan(
    loan_id: uuid.UUID,
    data: LoanPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.update_loan(db, user.id, loan_id, data)


@router.delete("/{loan_id}", status_code=204)
def delete_loan(
    loan_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    service.delete_loan(db, user.id, loan_id)


@router.post("/{loan_id}/payments", response_model=TransactionOut, status_code=201)
def create_payment(
    loan_id: uuid.UUID,
    data: PaymentIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.create_payment(db, user.id, loan_id, data)

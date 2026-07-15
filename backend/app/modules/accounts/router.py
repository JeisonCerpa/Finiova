import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.accounts import service
from app.modules.accounts.schemas import AccountIn, AccountOut, AccountPatch, AdjustIn, NetworthOut
from app.modules.transactions.schemas import TransactionOut
from app.modules.users.models import User

router = APIRouter(prefix="/accounts", tags=["accounts"])


# antes de /{account_id} para que "networth" no se intente parsear como UUID
@router.get("/networth", response_model=list[NetworthOut])
def networth(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return service.networth(db, user.id)


@router.get("", response_model=list[AccountOut])
def list_accounts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return service.list_accounts(db, user.id)


@router.post("", response_model=AccountOut, status_code=201)
def create_account(
    data: AccountIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.create_account(db, user.id, data)


@router.get("/{account_id}", response_model=AccountOut)
def get_account(
    account_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.get_account_with_balance(db, user.id, account_id)


@router.patch("/{account_id}", response_model=AccountOut)
def update_account(
    account_id: uuid.UUID,
    data: AccountPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.update_account(db, user.id, account_id, data)


@router.post("/{account_id}/adjust", response_model=TransactionOut, status_code=201)
def adjust_balance(
    account_id: uuid.UUID,
    data: AdjustIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.adjust_balance(db, user.id, account_id, data)


@router.delete("/{account_id}", status_code=204)
def delete_account(
    account_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    service.delete_account(db, user.id, account_id)

import uuid
from datetime import date as date_type

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.transactions import service
from app.modules.transactions.schemas import (
    TransactionIn,
    TransactionKind,
    TransactionOut,
    TransactionPage,
    TransactionPatch,
)
from app.modules.users.models import User

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=TransactionPage)
def list_transactions(
    account_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    kind: TransactionKind | None = None,
    date_from: date_type | None = Query(None, alias="from"),
    date_to: date_type | None = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = service.list_transactions(
        db, user.id, account_id, category_id, kind, date_from, date_to, page, size
    )
    return TransactionPage(items=items, total=total, page=page, size=size)


# antes de /{transaction_id} para que "export" no se parsee como UUID
@router.get("/export")
def export_transactions(
    account_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    kind: TransactionKind | None = None,
    date_from: date_type | None = Query(None, alias="from"),
    date_to: date_type | None = Query(None, alias="to"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    csv_text = service.export_csv(db, user.id, account_id, category_id, kind, date_from, date_to)
    return Response(
        content="\ufeff" + csv_text,  # BOM para que Excel abra bien los acentos
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="transacciones.csv"'},
    )


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(
    data: TransactionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.create_transaction(db, user.id, data)


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(
    transaction_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.get_transaction(db, user.id, transaction_id)


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(
    transaction_id: uuid.UUID,
    data: TransactionPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.update_transaction(db, user.id, transaction_id, data)


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(
    transaction_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    service.delete_transaction(db, user.id, transaction_id)

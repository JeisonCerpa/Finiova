import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.budgets import service
from app.modules.budgets.schemas import BudgetIn, BudgetOut, BudgetPatch
from app.modules.users.models import User

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("", response_model=list[BudgetOut])
def list_budgets(
    month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.list_budgets(db, user.id, month or date.today().strftime("%Y-%m"))


@router.post("", response_model=BudgetOut, status_code=201)
def create_budget(
    data: BudgetIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.create_budget(db, user.id, data)


@router.patch("/{budget_id}", response_model=BudgetOut)
def update_budget(
    budget_id: uuid.UUID,
    data: BudgetPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.update_budget(db, user.id, budget_id, data)


@router.delete("/{budget_id}", status_code=204)
def delete_budget(
    budget_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    service.delete_budget(db, user.id, budget_id)

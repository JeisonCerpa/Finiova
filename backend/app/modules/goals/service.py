import uuid
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account
from app.modules.accounts.service import _balances, get_account
from app.modules.goals.models import Goal
from app.modules.goals.schemas import GoalIn, GoalPatch


def _with_progress(db: Session, user_id: uuid.UUID, goals: list[Goal]) -> list[Goal]:
    deltas = _balances(db, user_id)
    accounts = {a.id: a for a in db.scalars(select(Account).where(Account.user_id == user_id))}
    for goal in goals:
        account = accounts[goal.account_id]
        goal.current_amount = account.initial_balance + deltas.get(account.id, Decimal("0"))
        goal.currency = account.currency
    return goals


def list_goals(db: Session, user_id: uuid.UUID) -> list[Goal]:
    goals = db.scalars(select(Goal).where(Goal.user_id == user_id).order_by(Goal.created_at)).all()
    return _with_progress(db, user_id, list(goals))


def get_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID) -> Goal:
    goal = db.get(Goal, goal_id)
    if goal is None or goal.user_id != user_id:
        raise HTTPException(status_code=404, detail="Meta no encontrada")
    return goal


def create_goal(db: Session, user_id: uuid.UUID, data: GoalIn) -> Goal:
    get_account(db, user_id, data.account_id)  # valida propiedad
    goal = Goal(user_id=user_id, **data.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _with_progress(db, user_id, [goal])[0]


def update_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID, data: GoalPatch) -> Goal:
    goal = get_goal(db, user_id, goal_id)
    values = data.model_dump(exclude_unset=True)
    if "account_id" in values:
        get_account(db, user_id, values["account_id"])
    for field, value in values.items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return _with_progress(db, user_id, [goal])[0]


def delete_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID) -> None:
    db.delete(get_goal(db, user_id, goal_id))
    db.commit()

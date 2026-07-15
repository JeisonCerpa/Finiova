import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.goals import service
from app.modules.goals.schemas import GoalIn, GoalOut, GoalPatch
from app.modules.users.models import User

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return service.list_goals(db, user.id)


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(
    data: GoalIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.create_goal(db, user.id, data)


@router.patch("/{goal_id}", response_model=GoalOut)
def update_goal(
    goal_id: uuid.UUID,
    data: GoalPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.update_goal(db, user.id, goal_id, data)


@router.delete("/{goal_id}", status_code=204)
def delete_goal(
    goal_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    service.delete_goal(db, user.id, goal_id)

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.categories import service
from app.modules.categories.schemas import CategoryIn, CategoryOut, CategoryPatch
from app.modules.users.models import User

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return service.list_categories(db, user.id)


@router.post("", response_model=CategoryOut, status_code=201)
def create_category(
    data: CategoryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.create_category(db, user.id, data)


@router.get("/{category_id}", response_model=CategoryOut)
def get_category(
    category_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return service.get_category(db, user.id, category_id)


@router.patch("/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: uuid.UUID,
    data: CategoryPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.update_category(db, user.id, category_id, data)


@router.delete("/{category_id}", status_code=204)
def delete_category(
    category_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    service.delete_category(db, user.id, category_id)

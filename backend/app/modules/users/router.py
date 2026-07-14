from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
)
from app.modules.users import service
from app.modules.users.models import User
from app.modules.users.schemas import LoginIn, RefreshIn, RegisterIn, TokenPair, UserOut

auth_router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


def _token_pair(user_id) -> TokenPair:
    return TokenPair(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
    )


@auth_router.post("/register", response_model=TokenPair, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    user = service.register_user(db, data)
    return _token_pair(user.id)


@auth_router.post("/login", response_model=TokenPair)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = service.authenticate(db, data.email, data.password)
    return _token_pair(user.id)


@auth_router.post("/refresh", response_model=TokenPair)
def refresh(data: RefreshIn):
    user_id = decode_token(data.refresh_token, "refresh")
    return _token_pair(user_id)


@users_router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

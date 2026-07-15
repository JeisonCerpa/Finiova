from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.modules.categories.service import seed_defaults
from app.modules.users.models import User
from app.modules.users.schemas import RegisterIn


def register_user(db: Session, data: RegisterIn) -> User:
    email = data.email.lower()
    exists = db.scalar(select(User).where(User.email == email))
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        )
    user = User(
        email=email,
        password_hash=hash_password(data.password),
        name=data.name,
        base_currency=data.base_currency.upper(),
    )
    db.add(user)
    db.flush()  # asigna user.id antes de sembrar las categorías
    seed_defaults(db, user.id)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Email o contraseña incorrectos"
        )
    return user

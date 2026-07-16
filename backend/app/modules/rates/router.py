from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.rates import service
from app.modules.rates.schemas import RatesOut
from app.modules.users.models import User

router = APIRouter(prefix="/rates", tags=["rates"])


@router.get("", response_model=RatesOut)
def get_rates(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rates, fetched_at = service.get_rates(db)
    return RatesOut(base=user.base_currency, fetched_at=fetched_at, rates=rates)

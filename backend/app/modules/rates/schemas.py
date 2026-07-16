from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class RatesOut(BaseModel):
    base: str
    fetched_at: datetime | None
    rates: dict[str, Decimal]

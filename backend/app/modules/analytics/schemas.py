import uuid
from decimal import Decimal

from pydantic import BaseModel


class MonthlyPoint(BaseModel):
    month: str
    income: Decimal
    expense: Decimal


class MonthlyOut(BaseModel):
    months: list[MonthlyPoint]
    currency: str
    missing_rates: list[str]


class CategoryTotal(BaseModel):
    category_id: uuid.UUID | None
    name: str
    total: Decimal


class ByCategoryOut(BaseModel):
    items: list[CategoryTotal]
    currency: str
    missing_rates: list[str]

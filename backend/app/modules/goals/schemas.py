import uuid
from datetime import date as date_type
from decimal import Decimal

from pydantic import BaseModel, Field


class GoalIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    account_id: uuid.UUID
    target_amount: Decimal = Field(gt=0)
    target_date: date_type | None = None


class GoalPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    account_id: uuid.UUID | None = None
    target_amount: Decimal | None = Field(None, gt=0)
    target_date: date_type | None = None


class GoalOut(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    account_id: uuid.UUID
    target_amount: Decimal
    target_date: date_type | None
    current_amount: Decimal
    currency: str

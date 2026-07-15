import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class BudgetIn(BaseModel):
    category_id: uuid.UUID
    amount: Decimal = Field(gt=0)


class BudgetPatch(BaseModel):
    amount: Decimal = Field(gt=0)


class BudgetOut(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    category_id: uuid.UUID
    amount: Decimal
    spent: Decimal

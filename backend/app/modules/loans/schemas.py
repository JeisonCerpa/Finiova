import uuid
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

LoanKind = Literal["borrowed", "lent"]


class LoanIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: LoanKind
    principal: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    description: str = Field("", max_length=255)


class LoanPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    principal: Decimal | None = Field(None, gt=0)
    description: str | None = Field(None, max_length=255)
    is_closed: bool | None = None
    # kind y currency no son editables: los pagos existentes quedarían inconsistentes


class LoanOut(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    kind: LoanKind
    principal: Decimal
    currency: str
    description: str
    is_closed: bool
    created_at: datetime
    paid_capital: Decimal
    pending: Decimal


class PaymentIn(BaseModel):
    account_id: uuid.UUID
    amount: Decimal = Field(gt=0)
    interest_amount: Decimal | None = Field(None, ge=0)
    date: date_type
    description: str = Field("", max_length=255)

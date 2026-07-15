import uuid
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

TransactionKind = Literal["income", "expense", "transfer"]


class TransactionIn(BaseModel):
    account_id: uuid.UUID
    kind: TransactionKind
    amount: Decimal = Field(gt=0)
    category_id: uuid.UUID | None = None
    transfer_account_id: uuid.UUID | None = None
    transfer_amount: Decimal | None = Field(None, gt=0)
    date: date_type
    description: str = Field("", max_length=255)


class TransactionPatch(BaseModel):
    amount: Decimal | None = Field(None, gt=0)
    category_id: uuid.UUID | None = None
    transfer_amount: Decimal | None = Field(None, gt=0)
    date: date_type | None = None
    description: str | None = Field(None, max_length=255)
    # kind y cuentas no son editables: borrar y recrear es más simple que revalidar todo


class TransactionOut(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    account_id: uuid.UUID
    kind: TransactionKind
    amount: Decimal
    currency: str
    category_id: uuid.UUID | None
    transfer_account_id: uuid.UUID | None
    transfer_amount: Decimal | None
    loan_id: uuid.UUID | None
    interest_amount: Decimal | None
    date: date_type
    description: str
    created_at: datetime


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    total: int
    page: int
    size: int

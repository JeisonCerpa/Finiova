import uuid
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

AccountType = Literal["cash", "bank", "credit_card", "savings", "investment"]


class AccountIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: AccountType
    currency: str = Field(min_length=3, max_length=3)
    initial_balance: Decimal = Decimal("0")


class AccountPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    type: AccountType | None = None
    initial_balance: Decimal | None = None
    is_archived: bool | None = None
    # currency no es editable: las transacciones existentes quedarían en moneda inconsistente


class AccountOut(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    type: AccountType
    currency: str
    initial_balance: Decimal
    is_archived: bool
    balance: Decimal

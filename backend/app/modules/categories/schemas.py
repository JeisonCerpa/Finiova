import uuid
from typing import Literal

from pydantic import BaseModel, Field

CategoryKind = Literal["income", "expense"]


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: CategoryKind
    parent_id: uuid.UUID | None = None


class CategoryPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    parent_id: uuid.UUID | None = None
    # kind no es editable: las transacciones ya clasificadas cambiarían de signo


class CategoryOut(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    kind: CategoryKind
    parent_id: uuid.UUID | None

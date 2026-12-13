import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.schemas.tags import TagOut


class TransactionCreate(BaseModel):
    amount: int = Field(..., gt=0)  # cents (D14)
    type: str = "EXPENSE"
    note: str | None = Field(default=None, max_length=500)
    category_id: uuid.UUID | None = None
    wallet_id: uuid.UUID | None = None
    occurred_at: date | None = None
    tag_ids: list[uuid.UUID] = []


class TransactionUpdate(BaseModel):
    amount: int | None = Field(default=None, gt=0)
    type: str | None = None
    note: str | None = Field(default=None, max_length=500)
    category_id: uuid.UUID | None = None
    wallet_id: uuid.UUID | None = None
    occurred_at: date | None = None
    # None = leave tags untouched; [] = remove all tags
    tag_ids: list[uuid.UUID] | None = None


class TransactionOut(BaseModel):
    id: uuid.UUID
    amount: int
    type: str
    note: str | None
    category_id: uuid.UUID | None
    wallet_id: uuid.UUID | None
    occurred_at: date
    tags: list[TagOut] = []

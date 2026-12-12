import uuid

from pydantic import BaseModel, Field


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)


class TagOut(BaseModel):
    id: uuid.UUID
    name: str


__all__ = ["TagCreate", "TagUpdate", "TagOut"]

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user
from app.services.catalog_service import (
    create_tag,
    delete_tag,
    list_tags,
    update_tag,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.tags import TagCreate, TagOut, TagUpdate

router = APIRouter(prefix="/tags", tags=["catalog"])


@router.get("", response_model=list[TagOut])
async def list_tags_endpoint(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[TagOut]:
    return await list_tags(db, user)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TagOut)
async def create_tag_endpoint(
    data: TagCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TagOut:
    return await create_tag(db, user, data)


@router.patch("/{tag_id}", response_model=TagOut)
async def update_tag_endpoint(
    tag_id: uuid.UUID,
    data: TagUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TagOut:
    return await update_tag(db, user, tag_id, data)


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag_endpoint(
    tag_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    await delete_tag(db, user, tag_id)

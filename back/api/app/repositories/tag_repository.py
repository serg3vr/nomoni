import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tag import Tag


async def list_user(db: AsyncSession, user_id: uuid.UUID) -> list[Tag]:
    result = await db.scalars(
        select(Tag).where(Tag.user_id == user_id).order_by(Tag.name)
    )
    return list(result)


async def get(
    db: AsyncSession, user_id: uuid.UUID, tag_id: uuid.UUID
) -> Tag | None:
    return await db.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == user_id)
    )


async def get_many(
    db: AsyncSession, user_id: uuid.UUID, tag_ids: list[uuid.UUID]
) -> list[Tag]:
    result = await db.scalars(
        select(Tag).where(Tag.user_id == user_id, Tag.id.in_(tag_ids))
    )
    return list(result)


async def name_exists(
    db: AsyncSession,
    user_id: uuid.UUID,
    name: str,
    exclude_id: uuid.UUID | None = None,
) -> bool:
    stmt = select(Tag).where(Tag.user_id == user_id, Tag.name == name)
    if exclude_id is not None:
        stmt = stmt.where(Tag.id != exclude_id)
    return (await db.scalar(stmt)) is not None


async def list_system_templates(
    db: AsyncSession, system_user_id: uuid.UUID
) -> list[Tag]:
    result = await db.scalars(
        select(Tag).where(Tag.user_id == system_user_id).order_by(Tag.name)
    )
    return list(result)


async def add(db: AsyncSession, tag: Tag) -> None:
    db.add(tag)
    await db.flush()


async def delete(db: AsyncSession, tag: Tag) -> None:
    await db.delete(tag)
    await db.flush()

import calendar
import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.tag import Tag
from app.models.transaction import TRANSACTION_TYPES, Transaction
from app.models.user import User
from app.models.wallet import Wallet
from app.repositories import (
    category_repository,
    tag_repository,
    transaction_repository,
    wallet_repository,
)
from app.schemas.transactions import TransactionCreate, TransactionUpdate


async def list_transactions(
    db: AsyncSession,
    user: User,
    year: int | None = None,
    month: int | None = None,
    category_id: uuid.UUID | None = None,
    wallet_id: uuid.UUID | None = None,
    pending: bool | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[Transaction]:
    if month is not None and year is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "year is required when month is given"
        )
    return await transaction_repository.list_user(
        db,
        user.id,
        year=year,
        month=month,
        category_id=category_id,
        wallet_id=wallet_id,
        pending=pending,
        limit=limit,
        offset=offset,
    )


async def get_transaction(
    db: AsyncSession, user: User, txn_id: uuid.UUID
) -> Transaction:
    txn = await transaction_repository.get(db, user.id, txn_id)
    if txn is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return txn


async def create_transaction(
    db: AsyncSession, user: User, data: TransactionCreate
) -> Transaction:
    if data.type not in TRANSACTION_TYPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid transaction type")
    # income never carries a category (categories are EXPENSE-only in the MVP)
    category_id = data.category_id if data.type == "EXPENSE" else None
    await _validate_refs(db, user, category_id, data.wallet_id)
    tags = await _validate_tags(db, user, data.tag_ids)
    txn = Transaction(
        user_id=user.id,
        type=data.type,
        category_id=category_id,
        wallet_id=data.wallet_id,
        amount=data.amount,
        note=data.note,
        occurred_at=data.occurred_at or date.today(),
        created_by=user.id,
    )
    txn.tags = tags
    await transaction_repository.add(db, txn)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Invalid category or wallet reference"
        )
    await db.refresh(txn)
    return txn


async def update_transaction(
    db: AsyncSession,
    user: User,
    txn_id: uuid.UUID,
    data: TransactionUpdate,
) -> Transaction:
    txn = await get_transaction(db, user, txn_id)
    update = data.model_dump(exclude_unset=True)
    new_type = update.get("type", txn.type)
    if new_type not in TRANSACTION_TYPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid transaction type")
    if new_type == "INCOME":
        # income never carries a category
        update["category_id"] = None
    elif "category_id" in update or "wallet_id" in update or "type" in update:
        await _validate_refs(
            db,
            user,
            update.get("category_id", txn.category_id),
            update.get("wallet_id", txn.wallet_id),
        )
    tag_ids = update.pop("tag_ids", None)
    tags = None
    if tag_ids is not None:
        tags = await _validate_tags(db, user, tag_ids)
    # only touch fields that actually change: a no-op PATCH must not
    # bump updated_at/updated_by
    changed = {
        field: value
        for field, value in update.items()
        if getattr(txn, field) != value
    }
    if not changed and tags is None:
        return txn
    for field, value in changed.items():
        setattr(txn, field, value)
    if tags is not None:
        txn.tags = tags
    txn.updated_by = user.id
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Invalid category or wallet reference"
        )
    await db.refresh(txn)
    return txn


async def delete_transaction(
    db: AsyncSession, user: User, txn_id: uuid.UUID
) -> None:
    txn = await get_transaction(db, user, txn_id)
    await transaction_repository.delete(db, txn)
    await db.commit()


async def _validate_tags(
    db: AsyncSession, user: User, tag_ids: list[uuid.UUID]
) -> list[Tag]:
    if not tag_ids:
        return []
    unique_ids = list(dict.fromkeys(tag_ids))
    tags = await tag_repository.get_many(db, user.id, unique_ids)
    if len(tags) != len(unique_ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tag not found")
    return tags


async def _validate_refs(
    db: AsyncSession,
    user: User,
    category_id: uuid.UUID | None,
    wallet_id: uuid.UUID | None,
) -> None:
    if category_id is not None:
        category: Category | None = await category_repository.get(
            db, user.id, category_id
        )
        if category is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
        if category.type != "EXPENSE":
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Only EXPENSE categories are allowed in the MVP",
            )
    if wallet_id is not None:
        wallet: Wallet | None = await wallet_repository.get(
            db, user.id, wallet_id
        )
        if wallet is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Wallet not found")

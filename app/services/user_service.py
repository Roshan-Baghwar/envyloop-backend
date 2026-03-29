from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException
from uuid import UUID
from datetime import datetime

from app.models.user import User
from app.core.security import hash_password, verify_password


# ── Get user by email ─────────────────────────────────────────

async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


# ── Get user by ID ────────────────────────────────────────────

async def get_user_by_id(db: AsyncSession, user_id: UUID) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ── Update email ──────────────────────────────────────────────

async def update_user_email(
    db: AsyncSession,
    user_id: UUID,
    new_email: str,
) -> User:
    # Check if email is already taken
    existing = await get_user_by_email(db, new_email)
    if existing and existing.id != user_id:
        raise HTTPException(status_code=400, detail="Email already in use")

    user = await get_user_by_id(db, user_id)
    user.email = new_email
    user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)
    return user


# ── Change password ───────────────────────────────────────────

async def change_password(
    db: AsyncSession,
    user_id: UUID,
    current_password: str,
    new_password: str,
) -> dict:
    user = await get_user_by_id(db, user_id)

    if not verify_password(current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    user.hashed_password = hash_password(new_password)
    user.updated_at = datetime.utcnow()

    await db.commit()
    return {"message": "Password updated successfully"}


# ── Delete account ────────────────────────────────────────────

async def delete_account(db: AsyncSession, user_id: UUID) -> dict:
    user = await get_user_by_id(db, user_id)
    await db.delete(user)
    await db.commit()
    return {"message": "Account deleted successfully"}
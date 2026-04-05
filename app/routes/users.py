from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.user import UserProfileUpdate, PasswordChange, UserSettingsResponse
from app.services.upload_service import upload_avatar
from app.services.user_service import (
    update_user_email,
    change_password,
    delete_account,
)

router = APIRouter(prefix="/users", tags=["Users"])


# ── Get current user profile ──────────────────────────────────

@router.get("/me", response_model=UserResponse)
async def get_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user


# ── Update email ──────────────────────────────────────────────

@router.patch("/me", response_model=UserResponse)
async def update_profile(
    profile_data: UserProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if profile_data.email:
        return await update_user_email(db, current_user.id, profile_data.email)
    return current_user


# ── Change password ───────────────────────────────────────────

@router.post("/me/change-password", response_model=UserSettingsResponse)
async def change_user_password(
    password_data: PasswordChange,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await change_password(
        db,
        current_user.id,
        password_data.current_password,
        password_data.new_password,
    )


# ── Delete account ────────────────────────────────────────────

@router.delete("/me", response_model=UserSettingsResponse)
async def delete_user_account(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await delete_account(db, current_user.id)


# ── Upload Avatar ────────────────────────────────────────────

@router.post("/me/avatar", response_model=UserResponse)
async def upload_user_avatar(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await upload_avatar(db, current_user.id, file)
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


# ── Update profile ────────────────────────────────────────────

class UserProfileUpdate(BaseModel):
    email: Optional[EmailStr] = None


# ── Change password ───────────────────────────────────────────

class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6)


# ── Response ──────────────────────────────────────────────────

class UserSettingsResponse(BaseModel):
    message: str
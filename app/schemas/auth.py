from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime
from typing import Optional


# ── Request schemas ──────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ── Response schemas ─────────────────────────────────────────

class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    is_active: bool
    is_superuser: bool
    binance_connected: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Binance connection ────────────────────────────────────────

class BinanceConnect(BaseModel):
    api_key: str = Field(min_length=10)
    api_secret: str = Field(min_length=10)


class BinanceConnectResponse(BaseModel):
    message: str
    binance_connected: bool


# ── Token ─────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
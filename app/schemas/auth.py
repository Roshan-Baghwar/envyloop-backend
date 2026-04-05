from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    is_active: bool
    is_superuser: bool
    binance_connected: bool
    created_at: datetime
    updated_at: datetime
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class BinanceConnect(BaseModel):
    api_key: str = Field(min_length=10)
    api_secret: str = Field(min_length=10)


class BinanceConnectResponse(BaseModel):
    message: str
    binance_connected: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
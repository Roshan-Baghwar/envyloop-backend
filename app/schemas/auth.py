from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime


# Base
class UserBase(BaseModel):
    email: EmailStr


# Register request
class UserCreate(UserBase):
    password: str = Field(min_length=6)


# Login request
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Response (safe user data)
class UserResponse(UserBase):
    id: UUID
    is_active: bool
    is_superuser: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Token response
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
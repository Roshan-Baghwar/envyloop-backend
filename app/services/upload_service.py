import os
import uuid
import shutil
from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.models.user import User

# Uploaded files directory
UPLOAD_DIR = "uploads/avatars"
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_SIZE_MB = 5


async def upload_avatar(
    db: AsyncSession,
    user_id: uuid.UUID,
    file: UploadFile,
) -> User:
    # Validate file type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only JPG, PNG, GIF, and WebP are allowed."
        )

    # Read file and check size
    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {MAX_SIZE_MB}MB."
        )

    # Create upload directory if it doesn't exist
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    # Generate unique filename
    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    filename = f"{uuid.uuid4()}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    # Save file to disk
    with open(filepath, 'wb') as f:
        f.write(contents)

    # Fetch user and update avatar_url
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Delete old avatar file if exists
    if user.avatar_url:
        old_path = user.avatar_url.lstrip('/')
        if os.path.exists(old_path):
            os.remove(old_path)

    user.avatar_url = f"/{filepath}"
    user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)
    return user
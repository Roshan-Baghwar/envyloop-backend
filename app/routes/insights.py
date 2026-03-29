from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.services.insights_service import get_ai_insights

router = APIRouter(prefix="/insights", tags=["AI Insights"])


@router.get("/")
async def get_insights(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Analyze trade history and return behavioral insights with a trader score.
    """
    return await get_ai_insights(db, current_user.id)
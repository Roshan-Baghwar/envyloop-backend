from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.auth import BinanceConnect, BinanceConnectResponse
from app.services.binance_service import (
    save_binance_credentials,
    disconnect_binance,
    sync_binance_futures_trades,
    get_binance_account_info,
)

router = APIRouter(prefix="/binance", tags=["Binance"])


@router.post("/connect", response_model=BinanceConnectResponse)
async def connect_binance(
    credentials: BinanceConnect,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Connect Binance account by saving encrypted API credentials."""
    await save_binance_credentials(
        db,
        current_user.id,
        credentials.api_key,
        credentials.api_secret,
    )
    return {
        "message": "Binance account connected successfully.",
        "binance_connected": True,
    }


@router.delete("/disconnect", response_model=BinanceConnectResponse)
async def disconnect_binance_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove Binance API credentials from account."""
    await disconnect_binance(db, current_user.id)
    return {
        "message": "Binance account disconnected.",
        "binance_connected": False,
    }


@router.post("/sync")
async def sync_trades(
    days_back: int = 30,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Sync Futures trade history from Binance. Default: last 30 days."""
    return await sync_binance_futures_trades(db, current_user.id, days_back)


@router.get("/account")
async def get_account_info(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get live Binance Futures account balance and P&L."""
    return await get_binance_account_info(db, current_user.id)
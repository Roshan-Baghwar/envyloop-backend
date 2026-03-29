from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.trade import TradeCreate, TradeResponse, TradeUpdate, TradeAnalyticsResponse
from app.services.trade_service import (
    create_trade,
    get_trades,
    get_trade_by_id,
    update_trade,
    delete_trade,
    get_trade_analytics,
    get_strategy_analytics,
    get_daily_pnl,
    get_equity_curve,
    get_timeframe_analytics,
)

router = APIRouter(prefix="/trades", tags=["Trades"])


# ── CRUD ──────────────────────────────────────────────────────

@router.post("/", response_model=TradeResponse, status_code=201)
async def create_trade_route(
    trade_data: TradeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await create_trade(db, current_user.id, trade_data)


@router.get("/", response_model=list[TradeResponse])
async def get_trades_route(
    symbol: Optional[str] = None,
    trade_type: Optional[str] = None,
    strategy: Optional[str] = None,
    is_open: Optional[bool] = None,
    skip: int = 0,
    limit: int = Query(20, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_trades(
        db,
        current_user.id,
        symbol,
        trade_type,
        strategy,
        is_open,
        skip,
        limit,
    )


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade_route(
    trade_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_trade_by_id(db, current_user.id, trade_id)


@router.patch("/{trade_id}", response_model=TradeResponse)
async def update_trade_route(
    trade_id: UUID,
    trade_data: TradeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await update_trade(db, current_user.id, trade_id, trade_data)


@router.delete("/{trade_id}")
async def delete_trade_route(
    trade_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await delete_trade(db, current_user.id, trade_id)


# ── Analytics ─────────────────────────────────────────────────

@router.get("/analytics/summary", response_model=TradeAnalyticsResponse)
async def get_analytics_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_trade_analytics(db, current_user.id)


@router.get("/analytics/strategy")
async def get_strategy_analytics_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_strategy_analytics(db, current_user.id)


@router.get("/analytics/daily")
async def get_daily_pnl_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_daily_pnl(db, current_user.id)


@router.get("/analytics/equity")
async def get_equity_curve_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_equity_curve(db, current_user.id)


@router.get("/analytics/timeframe")
async def get_timeframe_analytics_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_timeframe_analytics(db, current_user.id)
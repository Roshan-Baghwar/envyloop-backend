from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.trade import TradeCreate, TradeResponse, TradeUpdate
from app.services.trade_service import get_daily_pnl
from app.services.trade_service import get_equity_curve
from app.services.trade_service import update_trade
from app.services.trade_service import delete_trade
from app.services.trade_service import create_trade
from app.services.trade_service import get_trades
from app.services.trade_service import get_trade_analytics
from app.services.trade_service import get_strategy_analytics
from uuid import UUID

router = APIRouter(prefix="/trades", tags = ["Trades"])


@router.post("/", response_model = TradeResponse, status_code = 201)
async def create_trade_route(
    trade_data: TradeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await create_trade(db, current_user.id, trade_data)


@router.get("/", response_model = list[TradeResponse])
async def get_trades_route(
    symbol: str | None = None,
    trade_type: str | None = None,
    strategy: str | None = None,
    skip: int = 0,
    limit: int = Query(10, le = 100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_trades(
        db,
        current_user.id,
        symbol,
        trade_type,
        strategy,
        skip,
        limit
    )


@router.get("/analytics")
async def get_trade_analytics_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_trade_analytics(db, current_user.id)


@router.get("/analytics/strategy")
async def get_strategy_analytics_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_strategy_analytics(db, current_user.id)


@router.get("/analytics/daily")
async def get_daily_pnl_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_daily_pnl(db, current_user.id)


@router.get("/analytics/equity")
async def get_equity_curve_route(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_equity_curve(db, current_user.id)


@router.patch("/{trade_id}", response_model = TradeResponse)
async def update_trade_route(
    trade_id: UUID,
    trade_data: TradeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await update_trade(
        db,
        current_user.id,
        trade_id,
        trade_data
    )


@router.delete("/{trade_id}")
async def delete_trade_route(
    trade_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await delete_trade(
        db,
        current_user.id,
        trade_id
    )
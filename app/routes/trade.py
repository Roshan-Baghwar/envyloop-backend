from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.trade import Trade
from app.models.user import User
from app.schemas.trade import TradeCreate, TradeResponse
from sqlalchemy import select
from fastapi import Query

router = APIRouter(prefix="/trades", tags=["Trades"])


@router.post("/", response_model = TradeResponse)
async def create_trade(
    trade_data: TradeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    new_trade = Trade(
        user_id = current_user.id,
        symbol = trade_data.symbol,
        entry_price = trade_data.entry_price,
        exit_price = trade_data.exit_price,
        lot_size = trade_data.lot_size,
        pnl = trade_data.pnl,
        trade_type = trade_data.trade_type,
        strategy = trade_data.strategy,
        notes = trade_data.notes
    )

    db.add(new_trade)
    await db.commit()
    await db.refresh(new_trade)

    return new_trade

@router.get("/", response_model = list[TradeResponse])
async def get_trades(
    symbol: str | None = None,
    trade_type: str | None = None,
    strategy: str | None = None,
    skip: int = 0,
    limit: int = Query(10, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Trade).where(Trade.user_id == current_user.id)

    if symbol:
        query = query.where(Trade.symbol == symbol)

    if trade_type:
        query = query.where(Trade.trade_type == trade_type)

    if strategy:
        query = query.where(Trade.strategy == strategy)

    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    trades = result.scalars().all()

    return trades
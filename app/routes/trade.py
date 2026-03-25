from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.trade import Trade
from app.models.user import User
from app.schemas.trade import TradeCreate, TradeResponse
from sqlalchemy import select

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
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(Trade).where(Trade.user_id == current_user.id)
    )
    trades = result.scalars().all()
    return trades
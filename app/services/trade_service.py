from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.trade import Trade
from sqlalchemy import func
from datetime import date
from fastapi import HTTPException
from uuid import UUID


async def create_trade(db: AsyncSession, user_id: int, trade_data):
    new_trade = Trade(
        user_id = user_id,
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


async def get_trades(
    db: AsyncSession,
    user_id: int,
    symbol: str | None,
    trade_type: str | None,
    strategy: str | None,
    skip: int,
    limit: int
):
    query = select(Trade).where(Trade.user_id == user_id)

    if symbol:
        query = query.where(Trade.symbol == symbol)

    if trade_type:
        query = query.where(Trade.trade_type == trade_type)

    if strategy:
        query = query.where(Trade.strategy == strategy)

    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


async def get_trade_analytics(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(Trade).where(Trade.user_id == user_id)
    )
    trades = result.scalars().all()

    total_trades = len(trades)
    total_pnl = sum(t.pnl or 0 for t in trades)

    winning_trades = len([t for t in trades if t.pnl and t.pnl > 0])
    losing_trades = len([t for t in trades if t.pnl and t.pnl < 0])

    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

    return {
        "total_trades": total_trades,
        "total_pnl": total_pnl,
        "winning_trades": winning_trades,
        "losing_trades": losing_trades,
        "win_rate": round(win_rate, 2)
    }


async def get_strategy_analytics(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(Trade).where(Trade.user_id == user_id)
    )
    trades = result.scalars().all()

    strategy_data = {}

    for trade in trades:
        strategy = trade.strategy or "Unknown"

        if strategy not in strategy_data:
            strategy_data[strategy] = {
                "total_trades": 0,
                "total_pnl": 0,
                "wins": 0,
                "losses": 0
            }

        strategy_data[strategy]["total_trades"] += 1
        strategy_data[strategy]["total_pnl"] += trade.pnl or 0

        if trade.pnl:
            if trade.pnl > 0:
                strategy_data[strategy]["wins"] += 1
            elif trade.pnl < 0:
                strategy_data[strategy]["losses"] += 1

    for strategy in strategy_data:
        data = strategy_data[strategy]
        total = data["total_trades"]
        wins = data["wins"]

        data["win_rate"] = round((wins / total * 100), 2) if total > 0 else 0

    return strategy_data


async def get_daily_pnl(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(
            func.date(Trade.created_at).label("date"),
            func.sum(Trade.pnl).label("total_pnl")
        )
        .where(Trade.user_id == user_id)
        .group_by(func.date(Trade.created_at))
        .order_by(func.date(Trade.created_at))
    )

    rows = result.all()

    return [
        {
            "date": str(row.date),
            "pnl": float(row.total_pnl or 0)
        }
        for row in rows
    ]


async def get_equity_curve(db: AsyncSession, user_id: int):
    # reuse daily pnl query
    result = await db.execute(
        select(
            func.date(Trade.created_at).label("date"),
            func.sum(Trade.pnl).label("total_pnl")
        )
        .where(Trade.user_id == user_id)
        .group_by(func.date(Trade.created_at))
        .order_by(func.date(Trade.created_at))
    )

    rows = result.all()

    equity = 0
    curve = []

    for row in rows:
        daily_pnl = float(row.total_pnl or 0)
        equity += daily_pnl

        curve.append({
            "date": str(row.date),
            "equity": equity
        })

    return curve


async def update_trade(
    db: AsyncSession,
    user_id: UUID,
    trade_id: UUID,
    trade_data
):
    result = await db.execute(
        select(Trade).where(Trade.id == trade_id)
    )
    trade = result.scalar_one_or_none()

    # Trade not found
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")

    # Unauthorized
    if trade.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Only update provided fields
    update_data = trade_data.dict(exclude_unset=True)

    for key, value in update_data.items():
        setattr(trade, key, value)

    await db.commit()
    await db.refresh(trade)

    return trade


async def delete_trade(
    db: AsyncSession,
    user_id: UUID,
    trade_id: UUID
):
    result = await db.execute(
        select(Trade).where(Trade.id == trade_id)
    )
    trade = result.scalar_one_or_none()

    # Not found
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")

    # Unauthorized
    if trade.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Delete
    await db.delete(trade)
    await db.commit()

    return {"message": "Trade deleted successfully"}
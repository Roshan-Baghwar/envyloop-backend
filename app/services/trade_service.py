from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException
from uuid import UUID
from datetime import datetime

from app.models.trade import Trade


# ── Create ────────────────────────────────────────────────────

async def create_trade(db: AsyncSession, user_id: UUID, trade_data) -> Trade:
    new_trade = Trade(
        user_id=user_id,
        symbol=trade_data.symbol.upper(),
        trade_type=trade_data.trade_type,
        entry_price=trade_data.entry_price,
        exit_price=trade_data.exit_price,
        stop_loss=trade_data.stop_loss,
        take_profit=trade_data.take_profit,
        lot_size=trade_data.lot_size,
        pnl=trade_data.pnl,
        commission=trade_data.commission or 0.0,
        strategy=trade_data.strategy,
        timeframe=trade_data.timeframe,
        notes=trade_data.notes,
        is_open=trade_data.is_open or False,
        closed_at=trade_data.closed_at,
    )

    db.add(new_trade)
    await db.commit()
    await db.refresh(new_trade)
    return new_trade


# ── Get all trades (with filters) ─────────────────────────────

async def get_trades(
    db: AsyncSession,
    user_id: UUID,
    symbol: str | None,
    trade_type: str | None,
    strategy: str | None,
    is_open: bool | None,
    skip: int,
    limit: int,
) -> list[Trade]:
    query = select(Trade).where(Trade.user_id == user_id)

    if symbol:
        query = query.where(Trade.symbol == symbol.upper())
    if trade_type:
        query = query.where(Trade.trade_type == trade_type.upper())
    if strategy:
        query = query.where(Trade.strategy == strategy)
    if is_open is not None:
        query = query.where(Trade.is_open == is_open)

    query = query.order_by(Trade.created_at.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


# ── Get single trade ───────────────────────────────────────────

async def get_trade_by_id(db: AsyncSession, user_id: UUID, trade_id: UUID) -> Trade:
    result = await db.execute(
        select(Trade).where(Trade.id == trade_id)
    )
    trade = result.scalar_one_or_none()

    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    if trade.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    return trade


# ── Update ────────────────────────────────────────────────────

async def update_trade(
    db: AsyncSession,
    user_id: UUID,
    trade_id: UUID,
    trade_data,
) -> Trade:
    trade = await get_trade_by_id(db, user_id, trade_id)

    update_data = trade_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(trade, key, value)

    trade.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(trade)
    return trade


# ── Delete ────────────────────────────────────────────────────

async def delete_trade(db: AsyncSession, user_id: UUID, trade_id: UUID) -> dict:
    trade = await get_trade_by_id(db, user_id, trade_id)
    await db.delete(trade)
    await db.commit()
    return {"message": "Trade deleted successfully"}


# ── Core analytics ────────────────────────────────────────────

async def get_trade_analytics(db: AsyncSession, user_id: UUID) -> dict:
    result = await db.execute(
        select(Trade).where(Trade.user_id == user_id)
    )
    trades = result.scalars().all()

    closed_trades = [t for t in trades if not t.is_open and t.pnl is not None]
    open_trades = [t for t in trades if t.is_open]

    total_trades = len(trades)
    total_closed = len(closed_trades)
    total_open = len(open_trades)

    winning = [t for t in closed_trades if t.pnl > 0]
    losing = [t for t in closed_trades if t.pnl < 0]

    total_pnl = sum(t.pnl for t in closed_trades)
    win_rate = (len(winning) / total_closed * 100) if total_closed > 0 else 0

    average_win = sum(t.pnl for t in winning) / len(winning) if winning else 0
    average_loss = sum(t.pnl for t in losing) / len(losing) if losing else 0

    gross_profit = sum(t.pnl for t in winning)
    gross_loss = abs(sum(t.pnl for t in losing))
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else 0

    total_commission = sum(t.commission or 0 for t in trades)

    best_trade = max((t.pnl for t in closed_trades), default=0)
    worst_trade = min((t.pnl for t in closed_trades), default=0)

    # Average Risk/Reward
    rr_trades = [
        t for t in closed_trades
        if t.stop_loss and t.take_profit and t.entry_price
    ]
    if rr_trades:
        rr_values = []
        for t in rr_trades:
            risk = abs(t.entry_price - t.stop_loss)
            reward = abs(t.take_profit - t.entry_price)
            if risk > 0:
                rr_values.append(reward / risk)
        average_rr = sum(rr_values) / len(rr_values) if rr_values else 0
    else:
        average_rr = 0

    # Max drawdown
    max_drawdown = _calculate_max_drawdown(closed_trades)

    return {
        "total_trades": total_trades,
        "open_trades": total_open,
        "closed_trades": total_closed,
        "total_pnl": round(total_pnl, 2),
        "winning_trades": len(winning),
        "losing_trades": len(losing),
        "win_rate": round(win_rate, 2),
        "average_win": round(average_win, 2),
        "average_loss": round(average_loss, 2),
        "profit_factor": round(profit_factor, 2),
        "average_rr": round(average_rr, 2),
        "max_drawdown": round(max_drawdown, 2),
        "best_trade": round(best_trade, 2),
        "worst_trade": round(worst_trade, 2),
        "total_commission": round(total_commission, 2),
    }


def _calculate_max_drawdown(closed_trades: list) -> float:
    if not closed_trades:
        return 0.0

    sorted_trades = sorted(closed_trades, key=lambda t: t.created_at)

    equity = 0.0
    peak = 0.0
    max_dd = 0.0

    for trade in sorted_trades:
        equity += trade.pnl
        if equity > peak:
            peak = equity
        drawdown = peak - equity
        if drawdown > max_dd:
            max_dd = drawdown

    return max_dd


# ── Strategy analytics ────────────────────────────────────────

async def get_strategy_analytics(db: AsyncSession, user_id: UUID) -> dict:
    result = await db.execute(
        select(Trade).where(Trade.user_id == user_id)
    )
    trades = result.scalars().all()

    strategy_data = {}

    for trade in trades:
        strategy = trade.strategy or "Untagged"

        if strategy not in strategy_data:
            strategy_data[strategy] = {
                "total_trades": 0,
                "total_pnl": 0.0,
                "wins": 0,
                "losses": 0,
                "win_rate": 0.0,
                "average_pnl": 0.0,
            }

        strategy_data[strategy]["total_trades"] += 1

        if trade.pnl is not None:
            strategy_data[strategy]["total_pnl"] += trade.pnl
            if trade.pnl > 0:
                strategy_data[strategy]["wins"] += 1
            elif trade.pnl < 0:
                strategy_data[strategy]["losses"] += 1

    for strategy, data in strategy_data.items():
        total = data["total_trades"]
        wins = data["wins"]
        data["win_rate"] = round((wins / total * 100), 2) if total > 0 else 0
        data["average_pnl"] = round(data["total_pnl"] / total, 2) if total > 0 else 0
        data["total_pnl"] = round(data["total_pnl"], 2)

    return strategy_data


# ── Daily P&L ─────────────────────────────────────────────────

async def get_daily_pnl(db: AsyncSession, user_id: UUID) -> list:
    result = await db.execute(
        select(
            func.date(Trade.created_at).label("date"),
            func.sum(Trade.pnl).label("total_pnl"),
            func.count(Trade.id).label("trade_count"),
        )
        .where(Trade.user_id == user_id)
        .where(Trade.pnl.isnot(None))
        .group_by(func.date(Trade.created_at))
        .order_by(func.date(Trade.created_at))
    )

    rows = result.all()

    return [
        {
            "date": str(row.date),
            "pnl": round(float(row.total_pnl or 0), 2),
            "trade_count": row.trade_count,
        }
        for row in rows
    ]


# ── Equity curve ──────────────────────────────────────────────

async def get_equity_curve(db: AsyncSession, user_id: UUID) -> list:
    result = await db.execute(
        select(
            func.date(Trade.created_at).label("date"),
            func.sum(Trade.pnl).label("total_pnl"),
        )
        .where(Trade.user_id == user_id)
        .where(Trade.pnl.isnot(None))
        .group_by(func.date(Trade.created_at))
        .order_by(func.date(Trade.created_at))
    )

    rows = result.all()

    equity = 0.0
    curve = []

    for row in rows:
        daily_pnl = float(row.total_pnl or 0)
        equity += daily_pnl
        curve.append({
            "date": str(row.date),
            "equity": round(equity, 2),
            "daily_pnl": round(daily_pnl, 2),
        })

    return curve


# ── Timeframe analytics ───────────────────────────────────────

async def get_timeframe_analytics(db: AsyncSession, user_id: UUID) -> dict:
    result = await db.execute(
        select(Trade).where(Trade.user_id == user_id)
    )
    trades = result.scalars().all()

    timeframe_data = {}

    for trade in trades:
        tf = trade.timeframe or "Untagged"

        if tf not in timeframe_data:
            timeframe_data[tf] = {
                "total_trades": 0,
                "total_pnl": 0.0,
                "wins": 0,
                "losses": 0,
                "win_rate": 0.0,
            }

        timeframe_data[tf]["total_trades"] += 1

        if trade.pnl is not None:
            timeframe_data[tf]["total_pnl"] += trade.pnl or 0
            if trade.pnl > 0:
                timeframe_data[tf]["wins"] += 1
            elif trade.pnl < 0:
                timeframe_data[tf]["losses"] += 1

    for tf, data in timeframe_data.items():
        total = data["total_trades"]
        wins = data["wins"]
        data["win_rate"] = round((wins / total * 100), 2) if total > 0 else 0
        data["total_pnl"] = round(data["total_pnl"], 2)

    return timeframe_data
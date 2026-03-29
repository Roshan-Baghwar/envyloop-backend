from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime, timedelta
from collections import defaultdict

from app.models.trade import Trade


# ── Main insights engine ──────────────────────────────────────

async def get_ai_insights(db: AsyncSession, user_id: UUID) -> dict:
    """
    Analyze a user's trade history and return behavioral insights.
    Rule-based engine — LLM layer will be added on top later.
    """

    result = await db.execute(
        select(Trade)
        .where(Trade.user_id == user_id)
        .order_by(Trade.created_at.asc())
    )
    trades = result.scalars().all()

    if not trades:
        return {
            "insights": [],
            "score": None,
            "summary": "No trades found. Start logging your trades to get AI insights.",
        }

    closed_trades = [t for t in trades if not t.is_open and t.pnl is not None]

    insights = []

    # Run all detectors
    insights += _detect_overtrading(trades)
    insights += _detect_revenge_trading(closed_trades)
    insights += _detect_poor_rr(closed_trades)
    insights += _detect_inconsistent_lot_size(closed_trades)
    insights += _detect_time_of_day_patterns(closed_trades)
    insights += _detect_losing_streak(closed_trades)
    insights += _detect_strategy_performance(closed_trades)
    insights += _detect_holding_time_patterns(closed_trades)

    # Sort by severity
    severity_order = {"high": 0, "medium": 1, "low": 2}
    insights.sort(key=lambda x: severity_order.get(x["severity"], 3))

    # Calculate trader score
    score = _calculate_trader_score(closed_trades, insights)

    # Generate summary
    summary = _generate_summary(insights, score)

    return {
        "insights": insights,
        "score": score,
        "summary": summary,
        "total_insights": len(insights),
        "analyzed_trades": len(closed_trades),
    }


# ── Detector 1: Overtrading ───────────────────────────────────

def _detect_overtrading(trades: list) -> list:
    """Flag days where user placed too many trades."""
    insights = []

    trades_by_day = defaultdict(list)
    for trade in trades:
        day = trade.created_at.date()
        trades_by_day[day].append(trade)

    overtraded_days = {
        day: day_trades
        for day, day_trades in trades_by_day.items()
        if len(day_trades) >= 10
    }

    if not overtraded_days:
        return []

    worst_day = max(overtraded_days, key=lambda d: len(overtraded_days[d]))
    worst_count = len(overtraded_days[worst_day])
    total_overtraded = len(overtraded_days)

    # Check if overtraded days are profitable
    overtraded_pnls = [
        sum(t.pnl or 0 for t in day_trades)
        for day_trades in overtraded_days.values()
    ]
    losing_overtraded_days = sum(1 for pnl in overtraded_pnls if pnl < 0)

    severity = "high" if losing_overtraded_days > total_overtraded * 0.6 else "medium"

    insights.append({
        "type": "overtrading",
        "severity": severity,
        "title": "Overtrading Detected",
        "description": (
            f"You placed {worst_count} trades in a single day on {worst_day.strftime('%b %d')}. "
            f"Across {total_overtraded} days you exceeded 10 trades — "
            f"and {losing_overtraded_days} of those days were losing days. "
            "More trades doesn't mean more profit. Quality over quantity."
        ),
        "recommendation": "Set a maximum daily trade limit of 5-6 trades. Stop trading after 2 consecutive losses in a day.",
        "data": {
            "overtraded_days": total_overtraded,
            "worst_day_count": worst_count,
            "losing_overtraded_days": losing_overtraded_days,
        },
    })

    return insights


# ── Detector 2: Revenge trading ───────────────────────────────

def _detect_revenge_trading(closed_trades: list) -> list:
    """Detect trades placed immediately after a loss — emotional trading."""
    insights = []

    if len(closed_trades) < 3:
        return []

    revenge_count = 0
    revenge_losses = 0

    for i in range(1, len(closed_trades)):
        prev = closed_trades[i - 1]
        curr = closed_trades[i]

        if prev.pnl is None or curr.pnl is None:
            continue

        # Loss followed by a trade within 10 minutes
        time_gap = (curr.created_at - prev.created_at).total_seconds() / 60

        if prev.pnl < 0 and time_gap <= 10:
            revenge_count += 1
            if curr.pnl < 0:
                revenge_losses += 1

    if revenge_count == 0:
        return []

    loss_rate = (revenge_losses / revenge_count * 100) if revenge_count > 0 else 0
    severity = "high" if loss_rate >= 60 else "medium"

    insights.append({
        "type": "revenge_trading",
        "severity": severity,
        "title": "Revenge Trading Pattern",
        "description": (
            f"You've entered {revenge_count} trades within 10 minutes of a loss. "
            f"{revenge_losses} of those ({loss_rate:.0f}%) also resulted in losses. "
            "This is a classic revenge trading pattern driven by emotion, not analysis."
        ),
        "recommendation": "After any losing trade, implement a mandatory 15-minute break. Step away from the screen.",
        "data": {
            "revenge_trades": revenge_count,
            "revenge_losses": revenge_losses,
            "loss_rate": round(loss_rate, 1),
        },
    })

    return insights


# ── Detector 3: Poor Risk/Reward ──────────────────────────────

def _detect_poor_rr(closed_trades: list) -> list:
    """Detect if average losses are significantly larger than average wins."""
    insights = []

    winning = [t.pnl for t in closed_trades if t.pnl and t.pnl > 0]
    losing = [t.pnl for t in closed_trades if t.pnl and t.pnl < 0]

    if not winning or not losing:
        return []

    avg_win = sum(winning) / len(winning)
    avg_loss = abs(sum(losing) / len(losing))

    if avg_loss == 0:
        return []

    actual_rr = avg_win / avg_loss

    if actual_rr >= 1.0:
        return []

    severity = "high" if actual_rr < 0.5 else "medium"

    insights.append({
        "type": "poor_risk_reward",
        "severity": severity,
        "title": "Poor Risk/Reward Ratio",
        "description": (
            f"Your average win is ${avg_win:.2f} but your average loss is ${avg_loss:.2f}. "
            f"That's a {actual_rr:.2f}:1 ratio — meaning you need to win more than "
            f"{100 / (1 + actual_rr):.0f}% of the time just to break even. "
            "This is not sustainable long-term."
        ),
        "recommendation": "Only take trades where potential reward is at least 1.5x your risk. Use stop-loss and take-profit on every trade.",
        "data": {
            "average_win": round(avg_win, 2),
            "average_loss": round(avg_loss, 2),
            "actual_rr": round(actual_rr, 2),
        },
    })

    return insights


# ── Detector 4: Inconsistent position sizing ──────────────────

def _detect_inconsistent_lot_size(closed_trades: list) -> list:
    """Detect erratic lot sizes — sign of emotional decision making."""
    insights = []

    if len(closed_trades) < 5:
        return []

    lot_sizes = [t.lot_size for t in closed_trades if t.lot_size]

    if not lot_sizes:
        return []

    avg_lot = sum(lot_sizes) / len(lot_sizes)
    max_lot = max(lot_sizes)
    min_lot = min(lot_sizes)

    variance_ratio = max_lot / min_lot if min_lot > 0 else 0

    if variance_ratio < 3:
        return []

    severity = "high" if variance_ratio >= 5 else "medium"

    insights.append({
        "type": "inconsistent_sizing",
        "severity": severity,
        "title": "Inconsistent Position Sizing",
        "description": (
            f"Your lot sizes vary dramatically — from {min_lot} to {max_lot} "
            f"(a {variance_ratio:.1f}x difference). "
            "This suggests emotional position sizing — going big when confident "
            "or frustrated, and small when uncertain."
        ),
        "recommendation": "Define a fixed risk percentage per trade (e.g. 1-2% of account). Calculate lot size from that, never from gut feeling.",
        "data": {
            "min_lot": min_lot,
            "max_lot": max_lot,
            "avg_lot": round(avg_lot, 4),
            "variance_ratio": round(variance_ratio, 1),
        },
    })

    return insights


# ── Detector 5: Time of day patterns ─────────────────────────

def _detect_time_of_day_patterns(closed_trades: list) -> list:
    """Find hours where trader consistently loses money."""
    insights = []

    if len(closed_trades) < 10:
        return []

    hour_pnl = defaultdict(list)
    for trade in closed_trades:
        hour = trade.created_at.hour
        if trade.pnl is not None:
            hour_pnl[hour].append(trade.pnl)

    # Find consistently losing hours (min 3 trades, negative avg)
    losing_hours = []
    for hour, pnls in hour_pnl.items():
        if len(pnls) >= 3:
            avg = sum(pnls) / len(pnls)
            if avg < 0:
                losing_hours.append((hour, avg, len(pnls)))

    if not losing_hours:
        return []

    # Sort by worst average
    losing_hours.sort(key=lambda x: x[1])
    worst_hour, worst_avg, worst_count = losing_hours[0]

    hour_label = f"{worst_hour:02d}:00 - {worst_hour + 1:02d}:00 UTC"

    insights.append({
        "type": "time_of_day",
        "severity": "medium",
        "title": "Consistently Losing at Specific Hours",
        "description": (
            f"You lose an average of ${abs(worst_avg):.2f} per trade "
            f"during {hour_label} ({worst_count} trades analyzed). "
            f"You have {len(losing_hours)} time windows with negative average P&L."
        ),
        "recommendation": f"Avoid trading between {hour_label}. These hours may coincide with low liquidity or news events that don't suit your strategy.",
        "data": {
            "worst_hour": hour_label,
            "worst_avg_pnl": round(worst_avg, 2),
            "losing_hours_count": len(losing_hours),
        },
    })

    return insights


# ── Detector 6: Losing streaks ────────────────────────────────

def _detect_losing_streak(closed_trades: list) -> list:
    """Detect the longest losing streak and behavior after it."""
    insights = []

    if len(closed_trades) < 5:
        return []

    max_streak = 0
    current_streak = 0

    for trade in closed_trades:
        if trade.pnl and trade.pnl < 0:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 0

    if max_streak < 4:
        return []

    severity = "high" if max_streak >= 7 else "medium"

    insights.append({
        "type": "losing_streak",
        "severity": severity,
        "title": f"{max_streak}-Trade Losing Streak Detected",
        "description": (
            f"You've experienced a losing streak of {max_streak} consecutive trades. "
            "Extended losing streaks often indicate a strategy misalignment with "
            "current market conditions, or continued trading despite a broken edge."
        ),
        "recommendation": "If you lose 3 trades in a row, stop for the day. Review your setup before the next session. Never try to trade your way out of a losing streak.",
        "data": {
            "max_losing_streak": max_streak,
        },
    })

    return insights


# ── Detector 7: Strategy performance ─────────────────────────

def _detect_strategy_performance(closed_trades: list) -> list:
    """Identify underperforming strategies the user keeps using."""
    insights = []

    if len(closed_trades) < 10:
        return []

    strategy_data = defaultdict(list)
    for trade in closed_trades:
        if trade.strategy and trade.pnl is not None:
            strategy_data[trade.strategy].append(trade.pnl)

    if not strategy_data:
        return []

    bad_strategies = []
    for strategy, pnls in strategy_data.items():
        if len(pnls) >= 3:
            avg_pnl = sum(pnls) / len(pnls)
            win_rate = sum(1 for p in pnls if p > 0) / len(pnls) * 100
            if avg_pnl < 0 and win_rate < 40:
                bad_strategies.append({
                    "name": strategy,
                    "avg_pnl": round(avg_pnl, 2),
                    "win_rate": round(win_rate, 1),
                    "trade_count": len(pnls),
                })

    if not bad_strategies:
        return []

    worst = min(bad_strategies, key=lambda x: x["avg_pnl"])

    insights.append({
        "type": "strategy_underperforming",
        "severity": "medium",
        "title": f"Strategy '{worst['name']}' Is Underperforming",
        "description": (
            f"Your '{worst['name']}' strategy has a {worst['win_rate']}% win rate "
            f"and averages ${worst['avg_pnl']} per trade across {worst['trade_count']} trades. "
            "You're repeatedly using a strategy that isn't working."
        ),
        "recommendation": f"Paper trade '{worst['name']}' for 2 weeks before using real money again. Consider whether market conditions have changed.",
        "data": worst,
    })

    return insights


# ── Detector 8: Holding time patterns ────────────────────────

def _detect_holding_time_patterns(closed_trades: list) -> list:
    """Check if user cuts winners too early or holds losers too long."""
    insights = []

    trades_with_times = [
        t for t in closed_trades
        if t.closed_at and t.created_at and t.pnl is not None
    ]

    if len(trades_with_times) < 5:
        return []

    winning_durations = []
    losing_durations = []

    for trade in trades_with_times:
        duration = (trade.closed_at - trade.created_at).total_seconds() / 60
        if duration > 0:
            if trade.pnl > 0:
                winning_durations.append(duration)
            elif trade.pnl < 0:
                losing_durations.append(duration)

    if not winning_durations or not losing_durations:
        return []

    avg_win_duration = sum(winning_durations) / len(winning_durations)
    avg_loss_duration = sum(losing_durations) / len(losing_durations)

    # Holding losers 2x longer than winners is a red flag
    if avg_loss_duration < avg_win_duration * 2:
        return []

    insights.append({
        "type": "holding_losers",
        "severity": "medium",
        "title": "Holding Losers Too Long",
        "description": (
            f"You hold losing trades for an average of {avg_loss_duration:.0f} minutes, "
            f"but winning trades for only {avg_win_duration:.0f} minutes. "
            "You're cutting winners short and letting losers run — the opposite of good practice."
        ),
        "recommendation": "Always use a stop-loss. Let your take-profit targets play out. Never manually close a winning trade early out of fear.",
        "data": {
            "avg_win_duration_minutes": round(avg_win_duration, 1),
            "avg_loss_duration_minutes": round(avg_loss_duration, 1),
        },
    })

    return insights


# ── Trader score ──────────────────────────────────────────────

def _calculate_trader_score(closed_trades: list, insights: list) -> int:
    """
    Score from 0-100 based on trading behavior.
    Starts at 100, deducts for each issue found.
    """
    if not closed_trades:
        return None

    score = 100

    deductions = {
        "high": 20,
        "medium": 10,
        "low": 5,
    }

    for insight in insights:
        score -= deductions.get(insight["severity"], 5)

    return max(0, min(100, score))


# ── Summary ───────────────────────────────────────────────────

def _generate_summary(insights: list, score: int) -> str:
    if score is None:
        return "Not enough trade data to generate a summary."

    high_count = sum(1 for i in insights if i["severity"] == "high")
    medium_count = sum(1 for i in insights if i["severity"] == "medium")

    if score >= 80:
        return f"Your trading discipline is strong (score: {score}/100). Keep following your rules and reviewing your journal regularly."
    elif score >= 60:
        return f"Your trading has some areas to improve (score: {score}/100). Focus on the {high_count + medium_count} issues flagged below."
    elif score >= 40:
        return f"Several behavioral patterns are hurting your performance (score: {score}/100). Address the {high_count} high-severity issues first."
    else:
        return f"Your trading behavior needs significant improvement (score: {score}/100). Step back, review your rules, and focus on discipline before sizing up."
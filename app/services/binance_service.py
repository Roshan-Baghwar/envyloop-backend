from binance.client import Client
from binance.exceptions import BinanceAPIException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException
from uuid import UUID
from datetime import datetime, timedelta

from app.models.trade import Trade
from app.models.user import User
from app.core.encryption import encrypt, decrypt


# ── Validate API credentials ──────────────────────────────────

def validate_binance_credentials(api_key: str, api_secret: str) -> bool:
    """Test if the provided Binance API key and secret are valid."""
    try:
        client = Client(api_key, api_secret)
        client.futures_account_balance()
        return True
    except BinanceAPIException as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid Binance credentials: {e.message}"
        )
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not connect to Binance. Check your API key and secret."
        )


# ── Save API credentials ──────────────────────────────────────

async def save_binance_credentials(
    db: AsyncSession,
    user_id: UUID,
    api_key: str,
    api_secret: str,
) -> User:
    """Validate, encrypt and save Binance API credentials to user."""

    # Validate first
    validate_binance_credentials(api_key, api_secret)

    # Fetch user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Encrypt and save
    user.binance_api_key = encrypt(api_key)
    user.binance_api_secret = encrypt(api_secret)
    user.binance_connected = True
    user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)
    return user


# ── Disconnect Binance ────────────────────────────────────────

async def disconnect_binance(db: AsyncSession, user_id: UUID) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.binance_api_key = None
    user.binance_api_secret = None
    user.binance_connected = False
    user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)
    return user


# ── Get Binance client for a user ─────────────────────────────

def _get_client_for_user(user: User) -> Client:
    if not user.binance_connected or not user.binance_api_key:
        raise HTTPException(
            status_code=400,
            detail="Binance account not connected"
        )
    api_key = decrypt(user.binance_api_key)
    api_secret = decrypt(user.binance_api_secret)
    return Client(api_key, api_secret)


# ── Sync Futures trades ───────────────────────────────────────

async def sync_binance_futures_trades(
    db: AsyncSession,
    user_id: UUID,
    days_back: int = 30,
) -> dict:
    """
    Pull recent Futures trades from Binance and save new ones.
    Skips trades already in the database using binance_order_id.
    """

    # Fetch user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    client = _get_client_for_user(user)

    # Get existing binance_order_ids to avoid duplicates
    existing_result = await db.execute(
        select(Trade.binance_order_id).where(
            Trade.user_id == user_id,
            Trade.binance_order_id.isnot(None)
        )
    )
    existing_order_ids = set(existing_result.scalars().all())

    # Time range
    start_time = int((datetime.utcnow() - timedelta(days=days_back)).timestamp() * 1000)

    new_trades = []
    synced_count = 0
    skipped_count = 0

    try:
        # Get all Futures symbols the user has traded
        trades_raw = client.futures_account_trades(limit=1000, startTime=start_time)
    except BinanceAPIException as e:
        raise HTTPException(
            status_code=400,
            detail=f"Binance sync failed: {e.message}"
        )

    for t in trades_raw:
        order_id = str(t.get("orderId", ""))

        # Skip if already synced
        if order_id in existing_order_ids:
            skipped_count += 1
            continue

        # Parse trade data
        try:
            symbol = t.get("symbol", "")
            side = t.get("side", "BUY")          # BUY or SELL
            price = float(t.get("price", 0))
            qty = float(t.get("qty", 0))
            realized_pnl = float(t.get("realizedPnl", 0))
            commission = float(t.get("commission", 0))
            trade_time = t.get("time", 0)

            trade_datetime = datetime.utcfromtimestamp(trade_time / 1000)

            new_trade = Trade(
                user_id=user_id,
                symbol=symbol,
                trade_type=side,
                entry_price=price,
                lot_size=qty,
                pnl=realized_pnl,
                commission=commission,
                is_open=False,
                closed_at=trade_datetime,
                created_at=trade_datetime,
                binance_order_id=order_id,
            )

            db.add(new_trade)
            new_trades.append(new_trade)
            synced_count += 1

        except Exception:
            # Skip malformed trades silently
            continue

    await db.commit()

    return {
        "synced": synced_count,
        "skipped": skipped_count,
        "total_fetched": len(trades_raw),
        "message": f"Successfully synced {synced_count} new trades from Binance Futures.",
    }


# ── Get Binance account info ──────────────────────────────────

async def get_binance_account_info(db: AsyncSession, user_id: UUID) -> dict:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    client = _get_client_for_user(user)

    try:
        account = client.futures_account()
        return {
            "total_wallet_balance": float(account.get("totalWalletBalance", 0)),
            "total_unrealized_pnl": float(account.get("totalUnrealizedProfit", 0)),
            "total_margin_balance": float(account.get("totalMarginBalance", 0)),
            "available_balance": float(account.get("availableBalance", 0)),
        }
    except BinanceAPIException as e:
        raise HTTPException(
            status_code=400,
            detail=f"Could not fetch account info: {e.message}"
        )
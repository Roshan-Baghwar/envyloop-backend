from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


# ── Create ────────────────────────────────────────────────────

class TradeCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    trade_type: str = Field(pattern="^(BUY|SELL)$")
    entry_price: float = Field(gt=0)
    exit_price: Optional[float] = Field(default=None, gt=0)
    stop_loss: Optional[float] = Field(default=None, gt=0)
    take_profit: Optional[float] = Field(default=None, gt=0)
    lot_size: float = Field(gt=0)
    pnl: Optional[float] = None
    commission: Optional[float] = Field(default=0.0, ge=0)
    strategy: Optional[str] = Field(default=None, max_length=100)
    timeframe: Optional[str] = Field(default=None, max_length=10)
    notes: Optional[str] = None
    is_open: Optional[bool] = False
    closed_at: Optional[datetime] = None


# ── Update ────────────────────────────────────────────────────

class TradeUpdate(BaseModel):
    symbol: Optional[str] = Field(default=None, max_length=20)
    trade_type: Optional[str] = Field(default=None, pattern="^(BUY|SELL)$")
    entry_price: Optional[float] = Field(default=None, gt=0)
    exit_price: Optional[float] = Field(default=None, gt=0)
    stop_loss: Optional[float] = Field(default=None, gt=0)
    take_profit: Optional[float] = Field(default=None, gt=0)
    lot_size: Optional[float] = Field(default=None, gt=0)
    pnl: Optional[float] = None
    commission: Optional[float] = Field(default=None, ge=0)
    strategy: Optional[str] = Field(default=None, max_length=100)
    timeframe: Optional[str] = Field(default=None, max_length=10)
    notes: Optional[str] = None
    is_open: Optional[bool] = None
    closed_at: Optional[datetime] = None


# ── Response ──────────────────────────────────────────────────

class TradeResponse(BaseModel):
    id: UUID
    user_id: UUID
    symbol: str
    trade_type: str
    entry_price: float
    exit_price: Optional[float]
    stop_loss: Optional[float]
    take_profit: Optional[float]
    lot_size: float
    pnl: Optional[float]
    commission: Optional[float]
    strategy: Optional[str]
    timeframe: Optional[str]
    notes: Optional[str]
    is_open: bool
    binance_order_id: Optional[str]
    closed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Analytics ─────────────────────────────────────────────────

class TradeAnalyticsResponse(BaseModel):
    total_trades: int
    open_trades: int
    closed_trades: int
    total_pnl: float
    winning_trades: int
    losing_trades: int
    win_rate: float
    average_win: float
    average_loss: float
    profit_factor: float
    average_rr: float
    max_drawdown: float
    best_trade: float
    worst_trade: float
    total_commission: float
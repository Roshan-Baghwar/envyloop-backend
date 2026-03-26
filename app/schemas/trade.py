from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime

# Create Trade (Request)
class TradeCreate(BaseModel):
    symbol: str
    entry_price: float
    exit_price: Optional[float] = None
    lot_size: float
    pnl: Optional[float] = None
    trade_type: str
    strategy: Optional[str] = None
    notes: Optional[str] = None


# Response Model
class TradeResponse(BaseModel):
    id: UUID
    user_id: UUID
    symbol: str
    entry_price: float
    exit_price: Optional[float]
    lot_size: float
    pnl: Optional[float]
    trade_type: str
    strategy: Optional[str]
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# Update Trade
class TradeUpdate(BaseModel):
    symbol: Optional[str] = None
    entry_price: Optional[float] = None
    exit_price: Optional[float] = None
    lot_size: Optional[float] = None
    pnl: Optional[float] = None
    trade_type: Optional[str] = None
    strategy: Optional[str] = None
    notes: Optional[str] = None
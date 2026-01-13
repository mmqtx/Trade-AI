"""Market-related Pydantic models."""
from pydantic import BaseModel
from typing import List, Dict, Any
from datetime import datetime
from decimal import Decimal
from schemas.common import MarketSentiment


class Ticker(BaseModel):
    """Market ticker data."""
    symbol: str
    price: Decimal
    volume: Decimal
    change_24h: Decimal
    timestamp: datetime

    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat()
        }


class OrderBook(BaseModel):
    """Order book data."""
    symbol: str
    bids: List[tuple[Decimal, Decimal]]
    asks: List[tuple[Decimal, Decimal]]
    timestamp: datetime

    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat()
        }


class Candle(BaseModel):
    """Candlestick data."""
    symbol: str
    interval: str
    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal

    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat()
        }


class MarketAnalysis(BaseModel):
    """Market analysis report."""
    symbol: str
    timestamp: datetime
    current_price: Decimal
    trend: str
    sentiment: MarketSentiment
    indicators: Dict[str, Any]
    support_levels: List[float]
    resistance_levels: List[float]
    volume_24h: float
    price_change_24h: float

    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat()
        }

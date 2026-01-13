"""Common Pydantic models shared across the application."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum
from datetime import datetime
from decimal import Decimal


class SignalType(str, Enum):
    """Trading signal types."""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class RiskLevel(str, Enum):
    """Risk assessment levels."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class MarketSentiment(str, Enum):
    """Market sentiment indicators."""
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


class Signal(BaseModel):
    """Trading signal."""
    id: str
    symbol: str
    signal_type: SignalType
    price: Decimal
    confidence: float = Field(ge=0.0, le=1.0)
    timestamp: datetime
    reason: str
    metadata: Dict[str, Any] = {}

    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat()
        }


class RiskAssessment(BaseModel):
    """Risk assessment for a signal."""
    signal_id: str
    risk_level: RiskLevel
    approved: bool
    position_size: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    risk_reward_ratio: float
    timestamp: datetime
    reasoning: str

    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat()
        }


class MarketSymbol(BaseModel):
    """Trading symbol information."""
    symbol: str
    base_asset: str
    quote_asset: str
    min_quantity: Decimal
    max_quantity: Decimal
    quantity_precision: int
    price_precision: int

    class Config:
        json_encoders = {
            Decimal: str
        }

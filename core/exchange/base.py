"""Abstract exchange interface."""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from decimal import Decimal
from datetime import datetime
from pydantic import BaseModel


class ExchangeConnectionError(Exception):
    """Exchange connection error."""
    pass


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


class BaseExchange(ABC):
    """
    Abstract exchange interface.

    All exchange implementations must inherit from this class,
    ensuring consistent API across different exchanges.
    """

    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the exchange."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection to the exchange."""
        pass

    @abstractmethod
    async def get_ticker(self, symbol: str) -> Ticker:
        """Get current ticker data for a symbol."""
        pass

    @abstractmethod
    async def get_order_book(self, symbol: str, limit: int = 100) -> OrderBook:
        """Get order book for a symbol."""
        pass

    @abstractmethod
    async def get_candles(
        self,
        symbol: str,
        interval: str,
        limit: int = 100
    ) -> List[Candle]:
        """Get historical candlestick data."""
        pass

    @abstractmethod
    async def get_account_balance(self) -> Dict[str, Decimal]:
        """Get account balance."""
        pass

    @abstractmethod
    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None
    ) -> Dict[str, Any]:
        """Place an order."""
        pass

    @abstractmethod
    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancel an order."""
        pass

    @abstractmethod
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all open orders."""
        pass

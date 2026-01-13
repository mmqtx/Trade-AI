"""Exchange factory for creating exchange instances."""
from typing import Optional
from core.config import get_settings
from .base import BaseExchange
from .binance import BinanceExchange


class ExchangeFactory:
    """Factory for creating exchange instances."""

    @staticmethod
    async def create_exchange(
        exchange_name: Optional[str] = None,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        testnet: Optional[bool] = None
    ) -> BaseExchange:
        """
        Create an exchange instance based on the exchange name.

        This factory pattern makes it easy to add new exchanges.

        Args:
            exchange_name: Name of the exchange (e.g., "binance")
            api_key: API key for the exchange
            api_secret: API secret for the exchange
            testnet: Whether to use testnet

        Returns:
            BaseExchange: Connected exchange instance

        Raises:
            ValueError: If exchange is not supported
        """
        settings = get_settings()
        exchange_name = exchange_name or settings.exchange_name

        if exchange_name.lower() == "binance":
            api_key = api_key or settings.binance_api_key
            api_secret = api_secret or settings.binance_api_secret
            testnet = testnet if testnet is not None else settings.binance_testnet

            exchange = BinanceExchange(api_key, api_secret, testnet)
            await exchange.connect()
            return exchange
        else:
            raise ValueError(f"Unsupported exchange: {exchange_name}")

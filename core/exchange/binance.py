"""Binance exchange implementation."""
import logging
from typing import List, Optional, Dict, Any
from decimal import Decimal
from datetime import datetime

from binance import AsyncClient, BinanceAPIException

from .base import BaseExchange, Ticker, OrderBook, Candle, ExchangeConnectionError


class BinanceExchange(BaseExchange):
    """Binance exchange implementation."""

    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        super().__init__(api_key, api_secret, testnet)
        self.client: Optional[AsyncClient] = None
        self.logger = logging.getLogger("exchange.binance")

    async def connect(self) -> None:
        """Establish connection to Binance."""
        try:
            self.client = await AsyncClient.create(
                api_key=self.api_key,
                api_secret=self.api_secret,
                testnet=self.testnet
            )
            # Test connection
            await self.client.ping()
            self.logger.info("Connected to Binance")
        except BinanceAPIException as e:
            raise ExchangeConnectionError(f"Failed to connect to Binance: {str(e)}")

    async def disconnect(self) -> None:
        """Close Binance connection."""
        if self.client:
            await self.client.close_connection()
            self.logger.info("Disconnected from Binance")

    async def get_ticker(self, symbol: str) -> Ticker:
        """Get ticker for a symbol."""
        try:
            ticker = await self.client.get_symbol_ticker(symbol=symbol)
            stats = await self.client.get_ticker(symbol=symbol)

            return Ticker(
                symbol=symbol,
                price=Decimal(ticker['price']),
                volume=Decimal(stats['volume']),
                change_24h=Decimal(stats['priceChangePercent']),
                timestamp=datetime.utcnow()
            )
        except BinanceAPIException as e:
            self.logger.error(f"Error getting ticker for {symbol}: {str(e)}")
            raise

    async def get_order_book(self, symbol: str, limit: int = 100) -> OrderBook:
        """Get order book."""
        try:
            order_book = await self.client.get_order_book(symbol=symbol, limit=limit)

            bids = [(Decimal(b['price']), Decimal(b['qty'])) for b in order_book['bids']]
            asks = [(Decimal(a['price']), Decimal(a['qty'])) for a in order_book['asks']]

            return OrderBook(
                symbol=symbol,
                bids=bids,
                asks=asks,
                timestamp=datetime.utcnow()
            )
        except BinanceAPIException as e:
            self.logger.error(f"Error getting order book for {symbol}: {str(e)}")
            raise

    async def get_candles(
        self,
        symbol: str,
        interval: str,
        limit: int = 100
    ) -> List[Candle]:
        """Get candlestick data."""
        try:
            klines = await self.client.get_klines(
                symbol=symbol,
                interval=interval,
                limit=limit
            )

            candles = []
            for kline in klines:
                candles.append(Candle(
                    symbol=symbol,
                    interval=interval,
                    open_time=datetime.fromtimestamp(kline[0] / 1000),
                    open=Decimal(kline[1]),
                    high=Decimal(kline[2]),
                    low=Decimal(kline[3]),
                    close=Decimal(kline[4]),
                    volume=Decimal(kline[5])
                ))

            return candles
        except BinanceAPIException as e:
            self.logger.error(f"Error getting candles for {symbol}: {str(e)}")
            raise

    async def get_account_balance(self) -> Dict[str, Decimal]:
        """Get account balance."""
        try:
            account = await self.client.get_account()
            balances = {}

            for balance in account['balances']:
                if float(balance['free']) > 0 or float(balance['locked']) > 0:
                    balances[balance['asset']] = Decimal(balance['free'])

            return balances
        except BinanceAPIException as e:
            self.logger.error(f"Error getting account balance: {str(e)}")
            raise

    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None
    ) -> Dict[str, Any]:
        """Place an order."""
        try:
            order_params = {
                'symbol': symbol,
                'side': side,
                'type': order_type,
                'quantity': float(quantity)
            }

            if price and order_type == 'LIMIT':
                order_params['price'] = float(price)
                order_params['timeInForce'] = 'GTC'

            order = await self.client.create_order(**order_params)
            self.logger.info(f"Order placed: {order}")
            return order

        except BinanceAPIException as e:
            self.logger.error(f"Error placing order: {str(e)}")
            raise

    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancel an order."""
        try:
            await self.client.cancel_order(symbol=symbol, orderId=order_id)
            self.logger.info(f"Order {order_id} cancelled")
            return True
        except BinanceAPIException as e:
            self.logger.error(f"Error cancelling order {order_id}: {str(e)}")
            return False

    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get open orders."""
        try:
            if symbol:
                orders = await self.client.get_open_orders(symbol=symbol)
            else:
                orders = await self.client.get_open_orders()

            return orders
        except BinanceAPIException as e:
            self.logger.error(f"Error getting open orders: {str(e)}")
            raise

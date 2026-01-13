"""Signal Detection Agent - Uses LLM to analyze market data and detect trading signals."""
import json
from typing import Optional, List
from decimal import Decimal
from datetime import datetime
import logging

from agents.base import BaseAgent
from schemas.agent import AgentConfig
from schemas.common import Signal, SignalType
from core.exchange.base import BaseExchange
from services.notification.dispatcher import NotificationDispatcher


class SignalDetectionAgent(BaseAgent[None, List[Signal]]):
    """
    Agent for detecting trading signals using both technical indicators and LLM analysis.

    This agent monitors market data and generates trading signals
    based on a combination of technical analysis and AI-driven insights.
    """

    def __init__(
        self,
        config: AgentConfig,
        exchange: BaseExchange,
        notification_dispatcher: NotificationDispatcher
    ):
        super().__init__(config)
        self.exchange = exchange
        self.notification_dispatcher = notification_dispatcher

        # Extract agent-specific config
        self.symbols = config.config.get("symbols", ["BTCUSDT", "ETHUSDT"])
        self.min_volume = Decimal(str(config.config.get("min_volume", "1000000")))
        self.price_change_threshold = Decimal(str(config.config.get("price_change_threshold", "0.02")))

    async def validate_input(self, input_data: Optional[None] = None) -> bool:
        """Validate input (no input needed for this agent)."""
        return True

    async def run(self, input_data: Optional[None] = None) -> List[Signal]:
        """
        Main execution logic for signal detection.

        Returns:
            List of detected signals
        """
        self.logger.info("Running signal detection with LLM analysis")

        signals = []

        for symbol in self.symbols:
            try:
                # Get market data
                ticker = await self.exchange.get_ticker(symbol)
                candles = await self.exchange.get_candles(symbol, "1h", limit=24)

                # Check volume threshold
                if ticker.volume < self.min_volume:
                    self.logger.info(f"Skipping {symbol}: volume too low")
                    continue

                # Use LLM to analyze the market
                signal = await self._analyze_with_llm(symbol, ticker, candles)

                if signal:
                    signals.append(signal)
                    self.logger.info(f"Generated signal for {symbol}: {signal.signal_type.value}")

                    # Send notification
                    await self.notification_dispatcher.send_signal_notification(signal)

            except Exception as e:
                self.logger.error(f"Error analyzing {symbol}: {str(e)}")
                continue

        self.state.metrics["signals_detected"] = len(signals)
        return signals

    async def _analyze_with_llm(
        self,
        symbol: str,
        ticker,
        candles: List
    ) -> Optional[Signal]:
        """
        Use LLM to analyze market data and generate a signal.

        This combines technical data with AI reasoning for more intelligent signals.
        """
        # Prepare market data for LLM
        market_data = {
            "symbol": symbol,
            "current_price": str(ticker.price),
            "volume_24h": str(ticker.volume),
            "price_change_24h_percent": str(ticker.change_24h),
            "recent_candles": [
                {
                    "time": candle.open_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "open": str(candle.open),
                    "high": str(candle.high),
                    "low": str(candle.low),
                    "close": str(candle.close),
                    "volume": str(candle.volume)
                }
                for candle in candles[-10:]  # Last 10 candles
            ]
        }

        # Create prompt for LLM
        system_prompt = """You are an expert cryptocurrency trading analyst. Analyze the provided market data and generate trading signals.

Your analysis should consider:
1. Price momentum and trend direction
2. Volume patterns
3. Support and resistance levels
4. Overall market sentiment

Respond with a JSON object containing:
- signal_type: "BUY", "SELL", or "HOLD"
- confidence: a number between 0.0 and 1.0
- reasoning: a brief explanation (2-3 sentences) for your decision
- key_factors: list of 3-5 key factors that influenced your decision

Be conservative with your confidence levels. Only suggest BUY or SELL if you have strong conviction."""

        user_prompt = f"""Analyze this market data and provide a trading signal:

{json.dumps(market_data, indent=2)}

Provide your analysis in JSON format."""

        try:
            # Call LLM
            response = await self.call_llm_json(
                prompt=user_prompt,
                system_prompt=system_prompt
            )

            # Parse LLM response
            signal_type_str = response.get("signal_type", "HOLD").upper()
            confidence = float(response.get("confidence", 0.5))
            reasoning = response.get("reasoning", "AI-generated signal")
            key_factors = response.get("key_factors", [])

            # Validate and adjust
            if signal_type_str not in ["BUY", "SELL", "HOLD"]:
                signal_type_str = "HOLD"

            confidence = max(0.0, min(1.0, confidence))  # Clamp to [0, 1]

            # Skip HOLD signals (they're not actionable)
            if signal_type_str == "HOLD":
                return None

            # Create signal
            signal = Signal(
                id=self._generate_signal_id(symbol),
                symbol=symbol,
                signal_type=SignalType[signal_type_str],
                price=ticker.price,
                confidence=confidence,
                timestamp=datetime.utcnow(),
                reason=reasoning,
                metadata={
                    "key_factors": key_factors,
                    "volume": str(ticker.volume),
                    "change_24h": str(ticker.change_24h),
                    "analysis_method": "llm"
                }
            )

            return signal

        except Exception as e:
            self.logger.error(f"LLM analysis failed for {symbol}: {str(e)}")

            # Fallback to simple technical analysis
            return await self._fallback_analysis(symbol, ticker)

    async def _fallback_analysis(self, symbol: str, ticker) -> Optional[Signal]:
        """
        Fallback analysis using simple technical indicators if LLM fails.
        """
        try:
            # Simple price change threshold
            if abs(ticker.change_24h) >= self.price_change_threshold * 100:
                signal_type = SignalType.BUY if ticker.change_24h > 0 else SignalType.SELL
                confidence = min(abs(ticker.change_24h) / 10.0, 1.0)

                return Signal(
                    id=self._generate_signal_id(symbol),
                    symbol=symbol,
                    signal_type=signal_type,
                    price=ticker.price,
                    confidence=float(confidence),
                    timestamp=datetime.utcnow(),
                    reason=f"Price changed by {ticker.change_24h}% in 24h",
                    metadata={
                        "volume": str(ticker.volume),
                        "change_24h": str(ticker.change_24h),
                        "analysis_method": "fallback"
                    }
                )
        except Exception as e:
            self.logger.error(f"Fallback analysis failed for {symbol}: {str(e)}")

        return None

    def _generate_signal_id(self, symbol: str) -> str:
        """Generate unique signal ID."""
        return f"signal_{symbol}_{datetime.utcnow().timestamp()}"

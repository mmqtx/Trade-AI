"""Market Analysis Agent - Analyzes market trends using LLM and technical indicators."""
import json
from typing import Optional, List
from decimal import Decimal
from datetime import datetime
import logging

from agents.base import BaseAgent
from schemas.agent import AgentConfig
from schemas.market import MarketAnalysis, MarketSentiment
from core.exchange.base import BaseExchange
from services.notification.dispatcher import NotificationDispatcher


class MarketAnalysisAgent(BaseAgent[None, List[MarketAnalysis]]):
    """
    Agent for market analysis.

    This agent analyzes market trends, patterns, and generates
    market sentiment indicators using both technical analysis and LLM insights.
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
        self.symbols = config.config.get("symbols", ["BTCUSDT", "ETHUSDT", "BNBUSDT"])
        self.analysis_intervals = config.config.get("analysis_intervals", ["1h", "4h", "1d"])

    async def validate_input(self, input_data: Optional[None] = None) -> bool:
        """Validate input (no input needed for this agent)."""
        return True

    async def run(self, input_data: Optional[None] = None) -> List[MarketAnalysis]:
        """
        Analyze market conditions for configured symbols.

        Returns:
            List of market analysis reports
        """
        self.logger.info("Running market analysis with LLM")

        # Check if exchange is available
        if not self.exchange:
            self.logger.warning("Exchange not available, cannot perform market analysis")
            return []

        analyses = []

        for symbol in self.symbols:
            try:
                # Get market data
                ticker = await self.exchange.get_ticker(symbol)
                candles = await self.exchange.get_candles(
                    symbol=symbol,
                    interval=self.analysis_intervals[0],
                    limit=50
                )

                # Use LLM for comprehensive analysis
                analysis = await self._analyze_with_llm(symbol, ticker, candles)

                if analysis:
                    analyses.append(analysis)
                    self.logger.info(f"Market analysis completed for {symbol}")

            except Exception as e:
                self.logger.error(f"Error analyzing {symbol}: {str(e)}")
                continue

        # Generate overall market summary
        if analyses:
            await self.notification_dispatcher.send_market_summary(analyses)

        self.state.metrics["symbols_analyzed"] = len(analyses)
        return analyses

    async def _analyze_with_llm(
        self,
        symbol: str,
        ticker,
        candles: List
    ) -> Optional[MarketAnalysis]:
        """
        Use LLM to perform comprehensive market analysis.
        """
        # Prepare market data for LLM
        market_data = {
            "symbol": symbol,
            "current_price": str(ticker.price),
            "volume_24h": str(ticker.volume),
            "price_change_24h_percent": str(ticker.change_24h),
            "price_history": [
                {
                    "time": candle.open_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "open": str(candle.open),
                    "high": str(candle.high),
                    "low": str(candle.low),
                    "close": str(candle.close),
                    "volume": str(candle.volume)
                }
                for candle in candles[-20:]  # Last 20 candles
            ]
        }

        system_prompt = """你是一位专业的加密货币市场分析师。请对提供的市场数据进行全面的技术和情感分析。

你的分析应包括：
1. 趋势识别（看涨、看跌、中性）
2. 关键支撑位和阻力位
3. 成交量分析
4. 动量指标
5. 整体市场情绪

请用 JSON 格式回复，包含以下字段：
- trend: "BULLISH"（看涨）, "BEARISH"（看跌）, 或 "NEUTRAL"（中性）
- sentiment: "BULLISH", "BEARISH", 或 "NEUTRAL"
- support_levels: 3-5个支撑价位数组
- resistance_levels: 3-5个阻力价位数组
- key_indicators: 技术指标对象（RSI、MACD趋势、成交量趋势等）
- analysis_summary: 2-3句话的分析总结（用中文）
- trading_recommendation: 给交易者的简短建议（1-2句话，用中文）"""

        user_prompt = f"""请分析以下市场数据并提供全面的技术分析：

{json.dumps(market_data, indent=2)}

请用 JSON 格式提供你的分析。"""

        try:
            # Call LLM
            response = await self.call_llm_json(
                prompt=user_prompt,
                system_prompt=system_prompt
            )

            # Parse response
            trend = response.get("trend", "NEUTRAL").upper()
            sentiment_str = response.get("sentiment", "NEUTRAL").upper()
            support_levels = response.get("support_levels", [])
            resistance_levels = response.get("resistance_levels", [])
            key_indicators = response.get("key_indicators", {})
            analysis_summary = response.get("analysis_summary", "LLM-generated analysis")
            trading_recommendation = response.get("trading_recommendation", "")

            # Validate and normalize
            if trend not in ["BULLISH", "BEARISH", "NEUTRAL"]:
                trend = "NEUTRAL"

            if sentiment_str not in ["BULLISH", "BEARISH", "NEUTRAL"]:
                sentiment_str = "NEUTRAL"

            # Convert price levels to floats
            support_levels_float = [float(level) for level in support_levels[:5]]
            resistance_levels_float = [float(level) for level in resistance_levels[:5]]

            # Create analysis
            analysis = MarketAnalysis(
                symbol=symbol,
                timestamp=datetime.utcnow(),
                current_price=ticker.price,
                trend=trend,
                sentiment=MarketSentiment[sentiment_str],
                indicators={
                    **key_indicators,
                    "analysis_summary": analysis_summary,
                    "trading_recommendation": trading_recommendation,
                    "analysis_method": "llm"
                },
                support_levels=support_levels_float,
                resistance_levels=resistance_levels_float,
                volume_24h=float(ticker.volume),
                price_change_24h=float(ticker.change_24h)
            )

            return analysis

        except Exception as e:
            self.logger.error(f"LLM analysis failed for {symbol}: {str(e)}")
            # Fallback to simple technical analysis
            return await self._fallback_analysis(symbol, ticker, candles)

    async def _fallback_analysis(
        self,
        symbol: str,
        ticker,
        candles: List
    ) -> Optional[MarketAnalysis]:
        """
        Fallback to simple technical analysis.
        """
        try:
            # Simple trend determination
            if len(candles) >= 2:
                recent = candles[-1]
                previous = candles[-2]

                if recent.close > previous.close and ticker.change_24h > 0:
                    trend = "BULLISH"
                    sentiment = MarketSentiment.BULLISH
                elif recent.close < previous.close and ticker.change_24h < 0:
                    trend = "BEARISH"
                    sentiment = MarketSentiment.BEARISH
                else:
                    trend = "NEUTRAL"
                    sentiment = MarketSentiment.NEUTRAL
            else:
                trend = "NEUTRAL"
                sentiment = MarketSentiment.NEUTRAL

            # Calculate simple support/resistance
            lows = [float(c.low) for c in candles[-10:]]
            highs = [float(c.high) for c in candles[-10:]]

            support_levels = [min(lows[-5:]), min(lows)]
            resistance_levels = [max(highs[-5:]), max(highs)]

            analysis = MarketAnalysis(
                symbol=symbol,
                timestamp=datetime.utcnow(),
                current_price=ticker.price,
                trend=trend,
                sentiment=sentiment,
                indicators={
                    "analysis_summary": f"Simple technical analysis showing {trend.lower()} trend",
                    "trading_recommendation": "Use caution and wait for confirmation signals",
                    "analysis_method": "fallback"
                },
                support_levels=support_levels,
                resistance_levels=resistance_levels,
                volume_24h=float(ticker.volume),
                price_change_24h=float(ticker.change_24h)
            )

            return analysis

        except Exception as e:
            self.logger.error(f"Fallback analysis failed for {symbol}: {str(e)}")
            return None

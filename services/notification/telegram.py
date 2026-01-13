"""Telegram bot notification service."""
import logging
from typing import Optional

from telegram import Bot
from telegram.error import TelegramError

from .base import BaseNotificationService
from core.config import get_settings


class TelegramNotificationService(BaseNotificationService):
    """Telegram bot notification service."""

    def __init__(
        self,
        bot_token: Optional[str] = None,
        chat_id: Optional[str] = None
    ):
        settings = get_settings()
        self.bot_token = bot_token or settings.telegram_bot_token
        self.chat_id = chat_id or settings.telegram_chat_id
        self.bot: Optional[Bot] = None
        self.logger = logging.getLogger("services.telegram")

    async def initialize(self) -> None:
        """Initialize Telegram bot."""
        if not self.bot_token or not self.chat_id:
            self.logger.warning("Telegram credentials not configured")
            return

        self.bot = Bot(token=self.bot_token)
        self.logger.info("Telegram bot initialized")

    async def send_message(self, message: str) -> bool:
        """Send a text message via Telegram."""
        if not self.bot:
            self.logger.error("Telegram bot not initialized")
            return False

        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode="HTML"
            )
            self.logger.info(f"Message sent to Telegram: {message[:50]}...")
            return True
        except TelegramError as e:
            self.logger.error(f"Failed to send Telegram message: {str(e)}")
            return False

    async def send_formatted_message(self, **kwargs) -> bool:
        """Send a formatted message."""
        message_type = kwargs.get("message_type")

        if message_type == "signal":
            return await self._send_signal_message(**kwargs)
        elif message_type == "risk_assessment":
            return await self._send_risk_assessment_message(**kwargs)
        elif message_type == "market_summary":
            return await self._send_market_summary_message(**kwargs)
        else:
            return await self.send_message(kwargs.get("message", ""))

    async def _send_signal_message(self, **kwargs) -> bool:
        """Send a signal notification."""
        signal = kwargs.get("signal")
        if not signal:
            return False

        message = f"""🚨 <b>New Trading Signal</b>

📊 Symbol: {signal.symbol}
📈 Type: {signal.signal_type.value}
💰 Price: ${signal.price}
🎯 Confidence: {signal.confidence:.2%}

📝 Reason: {signal.reason}
⏰ Time: {signal.timestamp.strftime('%Y-%m-%d %H:%M:%S')}""".strip()

        return await self.send_message(message)

    async def _send_risk_assessment_message(self, **kwargs) -> bool:
        """Send a risk assessment notification."""
        assessment = kwargs.get("assessment")
        if not assessment:
            return False

        emoji = "✅" if assessment.approved else "❌"

        message = f"""{emoji} <b>Risk Assessment</b>

📊 Signal ID: {assessment.signal_id}
⚠️ Risk Level: {assessment.risk_level.value}
{'✅ Approved' if assessment.approved else '❌ Rejected'}

💵 Position Size: ${assessment.position_size}
🛑 Stop Loss: ${assessment.stop_loss}
🎯 Take Profit: ${assessment.take_profit}
📈 Risk/Reward: {assessment.risk_reward_ratio:.2f}

📝 {assessment.reasoning}""".strip()

        return await self.send_message(message)

    async def _send_market_summary_message(self, **kwargs) -> bool:
        """Send a market summary notification."""
        analyses = kwargs.get("analyses", [])
        if not analyses:
            return False

        message = "<b>📊 Market Analysis Summary</b>\n\n"

        for analysis in analyses:
            sentiment_emoji = {
                "BULLISH": "🚀",
                "BEARISH": "📉",
                "NEUTRAL": "➡️"
            }.get(analysis.sentiment.value, "📊")

            message += f"""
{sentiment_emoji} <b>{analysis.symbol}</b>
💰 ${analysis.current_price}
📈 {analysis.trend}
📊 Sentiment: {analysis.sentiment.value}
📉 24h Change: {analysis.price_change_24h:+.2f}%
"""

        return await self.send_message(message)

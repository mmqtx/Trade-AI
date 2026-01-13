"""Helper module to connect Telegram bot with agents."""
import logging
from typing import Optional
from agents.base import BaseAgent
from services.notification.telegram_bot import TelegramBotService


class BotAgentBridge:
    """
    Bridge between Telegram bot and trading agents.

    This class provides callback methods that can be used by the Telegram bot
    to trigger agent executions and return results.
    """

    def __init__(
        self,
        market_agent: Optional[BaseAgent] = None,
        signal_agent: Optional[BaseAgent] = None,
        llm_agent: Optional[BaseAgent] = None
    ):
        self.market_agent = market_agent
        self.signal_agent = signal_agent
        self.llm_agent = llm_agent
        self.logger = logging.getLogger("services.bot_bridge")

    async def execute_market_analysis(self) -> list:
        """Execute market analysis agent."""
        if not self.market_agent:
            self.logger.warning("Market analysis agent not available")
            return []

        try:
            self.logger.info("Executing market analysis agent")
            result = await self.market_agent.execute()
            return result if result else []
        except Exception as e:
            self.logger.error(f"Market analysis failed: {str(e)}")
            raise

    async def execute_signal_detection(self) -> list:
        """Execute signal detection agent."""
        if not self.signal_agent:
            self.logger.warning("Signal detection agent not available")
            return []

        try:
            self.logger.info("Executing signal detection agent")
            result = await self.signal_agent.execute()
            return result if result else []
        except Exception as e:
            self.logger.error(f"Signal detection failed: {str(e)}")
            raise

    async def execute_llm_chat(self, user_message: str) -> str:
        """
        Execute LLM chat - use agent's call_llm method.

        This acts as an AI trading assistant answering user questions.
        """
        if not self.llm_agent:
            return "⚠️ AI assistant not available."

        try:
            self.logger.info(f"Processing LLM chat request: {user_message[:50]}...")

            # Create trading assistant system prompt
            system_prompt = """你是一位专业的加密货币交易助手。你的职责是：

1. 回答关于交易策略、市场分析和风险管理的问题
2. 用简单的语言解释技术概念
3. 对交易决策提供平衡的观点
4. 始终强调风险管理，不要给出可能导致损失的建议

请用中文回答问题，保持简洁、专业和有用。使用格式化让回复更易读。"""

            # Use the agent's LLM capability
            response = await self.llm_agent.call_llm(
                prompt=user_message,
                system_prompt=system_prompt
            )

            return response

        except Exception as e:
            self.logger.error(f"LLM chat failed: {str(e)}")
            return f"❌ Sorry, I encountered an error: {str(e)}"

    def setup_bot_callbacks(self, bot_service: TelegramBotService) -> None:
        """Set up callbacks for the bot service."""
        bot_service.set_callbacks(
            market_analysis=self.execute_market_analysis,
            signal_detection=self.execute_signal_detection,
            llm_chat=self.execute_llm_chat
        )
        self.logger.info("Bot callbacks configured successfully")

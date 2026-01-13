"""Interactive Telegram bot with menu buttons and LLM integration."""
import logging
from typing import Optional, Callable, List, Dict, Any
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.error import TelegramError

from core.config import get_settings


class TelegramBotService:
    """
    Interactive Telegram bot with menu buttons and LLM integration.

    Features:
    - Command handlers for /start, /analyze, /suggest
    - Inline keyboard buttons
    - LLM-powered responses
    - Agent integration
    """

    def __init__(
        self,
        bot_token: Optional[str] = None,
        allowed_chat_ids: Optional[list] = None
    ):
        settings = get_settings()
        self.bot_token = bot_token or settings.telegram_bot_token
        self.allowed_chat_ids = allowed_chat_ids or ([settings.telegram_chat_id] if settings.telegram_chat_id else [])
        self.application: Optional[Application] = None
        self.logger = logging.getLogger("services.telegram_bot")

        # Agent callbacks (to be set from main.py)
        self.market_analysis_callback: Optional[Callable] = None
        self.signal_detection_callback: Optional[Callable] = None
        self.llm_chat_callback: Optional[Callable] = None

        # Running state
        self._running = False
        self._bot_task = None

    async def initialize(self) -> None:
        """Initialize the Telegram bot application."""
        if not self.bot_token:
            self.logger.warning("Telegram bot token not configured")
            return

        try:
            # Build application using ApplicationBuilder pattern
            self.application = (
                Application.builder()
                .token(self.bot_token)
                .build()
            )

            # Register handlers
            self._register_handlers()

            self.logger.info("Telegram bot application initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize Telegram bot: {str(e)}")

    def _register_handlers(self) -> None:
        """Register all command and message handlers."""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self._start_command))
        self.application.add_handler(CommandHandler("analyze", self._analyze_command))
        self.application.add_handler(CommandHandler("suggest", self._suggest_command))
        self.application.add_handler(CommandHandler("help", self._help_command))

        # Callback query handler (for button clicks)
        self.application.add_handler(CallbackQueryHandler(self._button_callback))

        # Message handler (for LLM chat)
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message)
        )

    async def _start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command - show main menu with keyboard."""
        if not self._is_authorized(update):
            await update.message.reply_text("⛔ 您没有权限使用此机器人。")
            return

        welcome_message = """🤖 <b>欢迎使用加密货币交易助手！</b>

我是基于 <b>通义千问 (Qwen LLM)</b> 驱动的 AI 加密货币交易助手。

<b>可用命令：</b>
/analyze - 深度市场分析
/suggest - 获取交易信号
/help - 显示帮助菜单

<b>或选择下方的选项：</b>"""

        # Create inline keyboard with buttons
        keyboard = [
            [
                InlineKeyboardButton("🔍 深度分析", callback_data="analyze"),
                InlineKeyboardButton("🎯 交易信号", callback_data="suggest"),
            ],
            [
                InlineKeyboardButton("🛡️ 风险评估", callback_data="risk"),
                InlineKeyboardButton("❓ 帮助", callback_data="help"),
            ]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            welcome_message,
            reply_markup=reply_markup,
            parse_mode="HTML"
        )

    async def _analyze_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /analyze command - trigger market analysis."""
        if not self._is_authorized(update):
            await update.message.reply_text("⛔ 您没有权限。")
            return

        await update.message.reply_text("🔍 <b>正在分析市场...</b>\n\n请稍候，我正在收集数据并使用 AI 生成分析报告...", parse_mode="HTML")

        if self.market_analysis_callback:
            try:
                analyses = await self.market_analysis_callback()
                await self._send_market_analysis_result(update, analyses)
            except Exception as e:
                self.logger.error(f"Market analysis failed: {str(e)}")
                await update.message.reply_text(f"❌ 分析失败: {str(e)}")
        else:
            await update.message.reply_text("⚠️ 市场分析服务暂不可用。")

    async def _suggest_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /suggest command - detect trading signals."""
        if not self._is_authorized(update):
            await update.message.reply_text("⛔ 您没有权限。")
            return

        await update.message.reply_text("🎯 <b>正在扫描交易信号...</b>\n\n分析市场状况中...", parse_mode="HTML")

        if self.signal_detection_callback:
            try:
                signals = await self.signal_detection_callback()
                await self._send_signals_result(update, signals)
            except Exception as e:
                self.logger.error(f"Signal detection failed: {str(e)}")
                await update.message.reply_text(f"❌ 信号检测失败: {str(e)}")
        else:
            await update.message.reply_text("⚠️ 信号检测服务暂不可用。")

    async def _help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command."""
        help_text = """📖 <b>如何使用本机器人</b>

<b>命令：</b>
/start - 显示主菜单
/analyze - 获取 AI 驱动的市场分析
/suggest - 查找交易机会
/help - 显示此帮助

<b>功能：</b>
• 使用通义千问 LLM 进行 AI 市场分析
• 实时交易信号检测
• 风险评估和仓位管理
• 与 AI 交易助手互动聊天

💬 <b>试试看！</b> 发送任何交易相关问题，我会以 AI 助手身份回答您！"""

        keyboard = [
            [InlineKeyboardButton("🔍 分析", callback_data="analyze")],
            [InlineKeyboardButton("🎯 信号", callback_data="suggest")],
            [InlineKeyboardButton("🏠 主菜单", callback_data="start")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(help_text, reply_markup=reply_markup, parse_mode="HTML")

    async def _button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle inline button clicks."""
        query = update.callback_query
        await query.answer()

        if not self._is_authorized(update):
            await query.edit_message_text("⛔ 您没有权限。")
            return

        action = query.data

        if action == "analyze":
            await query.edit_message_text("🔍 正在分析市场... 请稍候...")
            if self.market_analysis_callback:
                try:
                    analyses = await self.market_analysis_callback()
                    await self._send_market_analysis_result(update, analyses, message=query.message)
                except Exception as e:
                    await query.edit_message_text(f"❌ 分析失败: {str(e)}")

        elif action == "suggest":
            await query.edit_message_text("🎯 正在扫描信号... 请稍候...")
            if self.signal_detection_callback:
                try:
                    signals = await self.signal_detection_callback()
                    await self._send_signals_result(update, signals, message=query.message)
                except Exception as e:
                    await query.edit_message_text(f"❌ 信号检测失败: {str(e)}")

        elif action == "risk":
            await query.edit_message_text("🛡️ 正在进行风险评估...")
            # Risk assessment requires a signal, so we analyze first
            if self.market_analysis_callback:
                try:
                    analyses = await self.market_analysis_callback()
                    await self._send_market_analysis_result(update, analyses, message=query.message)
                except Exception as e:
                    await query.edit_message_text(f"❌ 评估失败: {str(e)}")

        elif action == "help" or action == "start":
            await query.edit_message_text(
                "🤖 <b>主菜单</b>\n\n请选择一个选项：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔍 分析", callback_data="analyze")],
                    [InlineKeyboardButton("🎯 信号", callback_data="suggest")],
                    [InlineKeyboardButton("🛡️ 风险检查", callback_data="risk")]
                ]),
                parse_mode="HTML"
            )

    async def _handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle text messages - route to LLM for intelligent responses."""
        if not self._is_authorized(update):
            await update.message.reply_text("⛔ 您没有权限。")
            return

        user_message = update.message.text
        self.logger.info(f"Received message from user: {user_message[:50]}...")

        # Show typing indicator
        await update.message.chat.send_action("typing")

        if self.llm_chat_callback:
            try:
                response = await self.llm_chat_callback(user_message)
                await update.message.reply_text(response, parse_mode="HTML")
            except Exception as e:
                self.logger.error(f"LLM chat failed: {str(e)}")
                await update.message.reply_text(
                    f"❌ 抱歉，我无法处理您的请求: {str(e)}\n\n"
                    f"请重试或使用 /analyze 查看市场分析。"
                )
        else:
            await update.message.reply_text(
                "⚠️ AI 聊天服务暂不可用。"
                "请使用 /analyze 或 /suggest 命令。"
            )

    async def _send_market_analysis_result(
        self,
        update: Update,
        analyses: list,
        message: Optional[Any] = None
    ) -> None:
        """Send market analysis results with LLM formatting."""
        if not analyses:
            result_text = """📊 <b>市场分析</b>

❌ 暂无分析结果。

请稍后重试或检查交易所连接是否正常。"""
        else:
            # Format results
            result_text = f"📊 <b>市场分析结果</b>\n\n已分析 {len(analyses)} 个交易对\n\n"

            for analysis in analyses:
                sentiment_emoji = {
                    "BULLISH": "🚀",
                    "BEARISH": "📉",
                    "NEUTRAL": "➡️"
                }.get(analysis.sentiment.value, "📊")

                # Translate sentiment to Chinese
                sentiment_zh = {
                    "BULLISH": "看涨",
                    "BEARISH": "看跌",
                    "NEUTRAL": "中性"
                }.get(analysis.sentiment.value, analysis.sentiment.value)

                result_text += f"""
{sentiment_emoji} <b>{analysis.symbol}</b>
💰 <b>价格:</b> ${analysis.current_price}
📈 <b>趋势:</b> {analysis.trend}
📊 <b>情绪:</b> {sentiment_zh}
📉 <b>24h 涨跌:</b> {analysis.price_change_24h:+.2f}%

<b>关键点位:</b>
支撑: {', '.join([f'${s:.2f}' for s in analysis.support_levels[:2]])}
阻力: {', '.join([f'${r:.2f}' for r in analysis.resistance_levels[:2]])}

{analysis.analysis_summary if analysis.analysis_summary else ''}

{'─' * 30}
"""

        # Add action buttons
        keyboard = [
            [
                InlineKeyboardButton("🔄 刷新", callback_data="analyze"),
                InlineKeyboardButton("🎯 查找信号", callback_data="suggest"),
            ],
            [InlineKeyboardButton("🏠 主菜单", callback_data="start")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if message:
            await message.edit_text(result_text, reply_markup=reply_markup, parse_mode="HTML")
        else:
            await update.message.reply_text(result_text, reply_markup=reply_markup, parse_mode="HTML")

    async def _send_signals_result(
        self,
        update: Update,
        signals: list,
        message: Optional[Any] = None
    ) -> None:
        """Send signal detection results with LLM commentary."""
        if not signals:
            # No signals - use LLM to explain why
            if self.llm_chat_callback:
                explanation_prompt = (
                    "作为加密货币交易分析师，请向交易员解释为什么我们现在不建议任何交易。"
                    "请简洁但有帮助。可能的原因包括低波动性、趋势不明确或等待更好的入场点。"
                )
                try:
                    ai_explanation = await self.llm_chat_callback(explanation_prompt)
                    result_text = f"""🎯 <b>信号检测结果</b>

{ai_explanation}

<b>快速操作:</b>
• 使用 /analyze 查看当前市场状况
• 等待更好的市场条件
"""
                except Exception as e:
                    result_text = f"""🎯 <b>信号检测结果</b>

❌ 目前未检测到交易信号。

市场条件不符合我们的标准。这可能意味着：
• 波动性较低
• 成交量不足
• 市场方向不明确

💡 <b>提示:</b> 使用 /analyze 获取当前市场概况。"""
            else:
                result_text = """🎯 <b>信号检测结果</b>

❌ 目前未检测到交易信号。

市场条件不符合我们生成信号的标准。

💡 尝试使用 /analyze 查看当前市场状况。"""
        else:
            # Found signals - display them
            result_text = f"🎯 <b>检测到交易信号！</b>\n\n发现 {len(signals)} 个信号：\n\n"

            for signal in signals:
                emoji = "📈" if signal.signal_type.value == "BUY" else "📉"
                signal_type_zh = "买入" if signal.signal_type.value == "BUY" else "卖出"
                result_text += f"""
{emoji} <b>{signal.symbol}</b>
<b>类型:</b> {signal_type_zh}
<b>价格:</b> ${signal.price}
<b>置信度:</b> {signal.confidence:.1%}

<b>原因:</b> {signal.reason}

{'─' * 30}
"""

        # Add action buttons
        keyboard = [
            [
                InlineKeyboardButton("🔄 刷新", callback_data="suggest"),
                InlineKeyboardButton("🔍 分析", callback_data="analyze"),
            ],
            [InlineKeyboardButton("🏠 主菜单", callback_data="start")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if message:
            await message.edit_text(result_text, reply_markup=reply_markup, parse_mode="HTML")
        else:
            await update.message.reply_text(result_text, reply_markup=reply_markup, parse_mode="HTML")

    def _is_authorized(self, update: Update) -> bool:
        """Check if user is authorized to use the bot."""
        if not self.allowed_chat_ids:
            return True  # Allow all if no restrictions

        chat_id = str(update.effective_chat.id)
        return chat_id in self.allowed_chat_ids

    async def start_polling(self) -> None:
        """Start the bot polling (runs in background)."""
        if not self.application:
            self.logger.error("Cannot start polling: bot not initialized")
            return

        if self._running:
            self.logger.warning("Bot is already running")
            return

        self._running = True
        try:
            # Initialize and start the application
            await self.application.initialize()
            await self.application.start()

            # Start polling - non-blocking in python-telegram-bot 20.x
            await self.application.updater.start_polling(drop_pending_updates=True)
            self.logger.info("Telegram bot polling started successfully")
        except Exception as e:
            self.logger.error(f"Failed to start polling: {str(e)}")
            self._running = False
            raise

    async def stop_polling(self) -> None:
        """Stop the bot polling."""
        if not self.application or not self._running:
            return

        self._running = False
        try:
            # Stop the updater
            if self.application.updater.is_running:
                await self.application.updater.stop()

            # Shutdown the application
            await self.application.stop()
            await self.application.shutdown()
            self.logger.info("Telegram bot polling stopped")
        except Exception as e:
            self.logger.error(f"Error stopping bot: {str(e)}")

    def set_callbacks(
        self,
        market_analysis: Optional[Callable] = None,
        signal_detection: Optional[Callable] = None,
        llm_chat: Optional[Callable] = None
    ) -> None:
        """Set agent callbacks for bot actions."""
        if market_analysis:
            self.market_analysis_callback = market_analysis
        if signal_detection:
            self.signal_detection_callback = signal_detection
        if llm_chat:
            self.llm_chat_callback = llm_chat

    @property
    def is_running(self) -> bool:
        """Check if bot is running."""
        return self._running

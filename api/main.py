"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import asyncio

from core.config import get_settings
from api.routes import agents, signals, health
from api.middleware.error_handler import add_error_handlers
from api.dependencies import set_dependencies
from services.notification.dispatcher import NotificationDispatcher
from services.notification.telegram import TelegramNotificationService
from services.notification.telegram_bot import TelegramBotService
from services.notification.bot_agent_bridge import BotAgentBridge
from core.exchange.factory import ExchangeFactory
from agents.signal.detection_agent import SignalDetectionAgent
from agents.risk.management_agent import RiskManagementAgent
from agents.market.analysis_agent import MarketAnalysisAgent
from schemas.agent import AgentConfig

settings = get_settings()
logger = logging.getLogger(__name__)

# Global dependencies
exchange = None
notification_dispatcher = None
telegram_bot_service = None
bot_polling_task = None
agents_registry = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    logger.info("Starting Crypto Agent application...")

    global exchange, notification_dispatcher, agents_registry

    # Initialize exchange connection
    try:
        exchange = await ExchangeFactory.create_exchange()
        logger.info("Exchange connected successfully")
    except Exception as e:
        logger.warning(f"Failed to connect to exchange: {str(e)}")
        # Continue without exchange for testing

    # Initialize notification services
    try:
        telegram_service = TelegramNotificationService()
        await telegram_service.initialize()

        notification_dispatcher = NotificationDispatcher(services=[telegram_service])
        await notification_dispatcher.initialize()
        logger.info("Notification services initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize notification services: {str(e)}")

    # Initialize interactive Telegram bot
    global telegram_bot_service, bot_polling_task
    try:
        telegram_bot_service = TelegramBotService()
        await telegram_bot_service.initialize()
        logger.info("Telegram bot service initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize Telegram bot: {str(e)}")

    # Initialize agents
    if "signal_detection" in settings.agents_enabled:
        try:
            signal_config = AgentConfig(
                agent_id="signal_detection_1",
                agent_name="Signal Detection Agent",
                enabled=True,
                update_interval=settings.agent_update_interval,
                config={
                    "symbols": ["BTCUSDT", "ETHUSDT"],
                    "min_volume": "1000000",
                    "price_change_threshold": "0.02"
                }
            )
            signal_agent = SignalDetectionAgent(
                config=signal_config,
                exchange=exchange,
                notification_dispatcher=notification_dispatcher
            )
            await signal_agent.initialize()
            agents_registry["signal_detection"] = signal_agent
            logger.info("Signal Detection Agent initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Signal Detection Agent: {str(e)}")

    if "risk_management" in settings.agents_enabled:
        try:
            risk_config = AgentConfig(
                agent_id="risk_management_1",
                agent_name="Risk Management Agent",
                enabled=True,
                config={
                    "max_position_size": "1000",
                    "max_daily_loss": "100",
                    "max_risk_per_trade": "0.02",
                    "stop_loss_percentage": "0.05",
                    "take_profit_percentage": "0.10"
                }
            )
            risk_agent = RiskManagementAgent(
                config=risk_config,
                exchange=exchange
            )
            await risk_agent.initialize()
            agents_registry["risk_management"] = risk_agent
            logger.info("Risk Management Agent initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Risk Management Agent: {str(e)}")

    if "market_analysis" in settings.agents_enabled:
        try:
            analysis_config = AgentConfig(
                agent_id="market_analysis_1",
                agent_name="Market Analysis Agent",
                enabled=True,
                config={
                    "symbols": ["BTCUSDT", "ETHUSDT", "BNBUSDT"],
                    "analysis_intervals": ["1h", "4h", "1d"]
                }
            )
            analysis_agent = MarketAnalysisAgent(
                config=analysis_config,
                exchange=exchange,
                notification_dispatcher=notification_dispatcher
            )
            await analysis_agent.initialize()
            agents_registry["market_analysis"] = analysis_agent
            logger.info("Market Analysis Agent initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Market Analysis Agent: {str(e)}")

    # Setup bot-agent bridge and callbacks
    if telegram_bot_service and len(agents_registry) > 0:
        try:
            # Create bridge with available agents
            bridge = BotAgentBridge(
                market_agent=agents_registry.get("market_analysis"),
                signal_agent=agents_registry.get("signal_detection"),
                llm_agent=agents_registry.get("market_analysis")  # Use market_analysis for LLM
            )
            bridge.setup_bot_callbacks(telegram_bot_service)
            logger.info("Telegram bot callbacks configured")
        except Exception as e:
            logger.error(f"Failed to setup bot callbacks: {str(e)}")

    # Start Telegram bot polling in background
    if telegram_bot_service and settings.telegram_enabled:
        try:
            # Create background task for bot polling
            loop = asyncio.get_event_loop()
            bot_polling_task = loop.create_task(telegram_bot_service.start_polling())
            logger.info("Telegram bot polling started in background")
        except Exception as e:
            logger.error(f"Failed to start bot polling: {str(e)}")

    # Set dependencies for routes
    set_dependencies(exchange, notification_dispatcher, agents_registry)

    logger.info(f"Initialized {len(agents_registry)} agents")

    yield

    # Shutdown
    logger.info("Shutting down Crypto Agent application...")

    # Stop Telegram bot polling
    if bot_polling_task:
        try:
            bot_polling_task.cancel()
            logger.info("Bot polling task cancelled")
        except Exception as e:
            logger.error(f"Error cancelling bot task: {str(e)}")

    if telegram_bot_service:
        try:
            await telegram_bot_service.stop_polling()
            logger.info("Telegram bot stopped")
        except Exception as e:
            logger.error(f"Error stopping bot: {str(e)}")

    # Cleanup agents
    for agent in agents_registry.values():
        try:
            await agent.cleanup()
        except Exception as e:
            logger.error(f"Error cleaning up agent: {str(e)}")

    # Cleanup exchange
    if exchange:
        try:
            await exchange.disconnect()
        except Exception as e:
            logger.error(f"Error disconnecting exchange: {str(e)}")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multi-agent cryptocurrency contract assistant with LLM-powered analysis",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add error handlers
add_error_handlers(app)

# Include routers
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(signals.router, prefix="/api/signals", tags=["signals"])
app.include_router(health.router, prefix="/api/health", tags=["health"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "features": {
            "llm_powered": True,
            "llm_model": settings.llm_model,
            "exchange": settings.exchange_name,
            "agents_enabled": settings.agents_enabled
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )

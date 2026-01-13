"""Configuration management using Pydantic Settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator, BeforeValidator
from typing import Optional, List, Any, Union, Annotated
from functools import lru_cache
from dotenv import load_dotenv
import json

# Load .env file into environment variables manually
load_dotenv()


def parse_comma_separated_list(v: Any) -> List[str]:
    """Parse comma-separated string or JSON list into a list of strings."""
    if isinstance(v, str):
        # Try to parse as JSON first
        try:
            parsed = json.loads(v)
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
        except json.JSONDecodeError:
            # If not JSON, parse as comma-separated
            return [s.strip() for s in v.split(',') if s.strip()]
    elif isinstance(v, list):
        return [str(item) for item in v]
    return v


class Settings(BaseSettings):
    """Application settings using Pydantic Settings."""

    # Application
    app_name: str = "Crypto Agent"
    app_version: str = "0.1.0"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Exchange
    exchange_name: str = "binance"
    binance_api_key: Optional[str] = None
    binance_api_secret: Optional[str] = None
    binance_testnet: bool = False

    # Telegram
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    telegram_enabled: bool = False

    # Agents
    agents_enabled: Annotated[List[str], BeforeValidator(parse_comma_separated_list)] = ["signal_detection", "risk_management", "market_analysis"]
    agent_update_interval: int = 60

    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None

    # Database (for future use)
    database_url: Optional[str] = None

    # LLM Configuration (Qwen/Tongyi Qianwen)
    llm_api_key: Optional[str] = None
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_model: str = "qwen-plus"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2000
    llm_timeout: int = 30

    model_config = SettingsConfigDict(
        env_file=None,  # Disable automatic .env loading
        case_sensitive=False,
        env_prefix=""
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

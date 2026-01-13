"""Agent-related Pydantic models."""
from pydantic import BaseModel
from typing import Dict, Any, Optional
from datetime import datetime


class AgentConfig(BaseModel):
    """Base agent configuration."""
    agent_id: str
    agent_name: str
    enabled: bool = True
    update_interval: int = 60  # seconds
    max_retries: int = 3
    timeout: int = 30  # seconds
    config: Dict[str, Any] = {}  # Agent-specific configuration


class AgentState(BaseModel):
    """Agent runtime state."""
    agent_id: str
    is_running: bool
    last_run: Optional[datetime] = None
    last_success: Optional[datetime] = None
    last_error: Optional[str] = None
    error_count: int = 0
    metrics: Dict[str, Any] = {}

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

"""Health check endpoints."""
from fastapi import APIRouter, Depends
from datetime import datetime

from api.dependencies import get_exchange, get_agents

router = APIRouter()


@router.get("/")
async def health_check(exchange=Depends(get_exchange), agents=Depends(get_agents)):
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "exchange_connected": exchange is not None,
        "agents_count": len(agents)
    }


@router.get("/detailed")
async def detailed_health(exchange=Depends(get_exchange), agents=Depends(get_agents)):
    """Detailed health check with agent states."""
    agents_status = {}

    for agent_name, agent in agents.items():
        state = agent.get_state()
        agents_status[agent_name] = {
            "enabled": agent.config.enabled,
            "is_running": state.is_running,
            "last_run": state.last_run.isoformat() if state.last_run else None,
            "error_count": state.error_count
        }

    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "exchange_connected": exchange is not None,
        "agents": agents_status
    }

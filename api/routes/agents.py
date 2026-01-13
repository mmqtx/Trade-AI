"""Agent management endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any

from api.dependencies import get_agents, _agents_registry

router = APIRouter()


@router.get("/", response_model=Dict[str, Dict[str, Any]])
async def list_agents(agents=Depends(get_agents)):
    """List all registered agents."""
    return {
        agent_id: agent.get_config().model_dump()
        for agent_id, agent in agents.items()
    }


def get_agent_by_name(agent_name: str):
    """Get agent by name (helper function)."""
    agent = _agents_registry.get(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent {agent_name} not found")
    return agent


@router.get("/{agent_name}/state")
async def get_agent_state(agent_name: str):
    """Get the current state of an agent."""
    agent = get_agent_by_name(agent_name)
    return agent.get_state()


@router.post("/{agent_name}/execute")
async def execute_agent(agent_name: str):
    """Manually trigger agent execution."""
    agent = get_agent_by_name(agent_name)
    try:
        result = await agent.execute()
        return {
            "agent": agent_name,
            "status": "success",
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{agent_name}/toggle")
async def toggle_agent(agent_name: str):
    """Enable or disable an agent."""
    agent = get_agent_by_name(agent_name)
    config = agent.get_config()
    config.enabled = not config.enabled

    return {
        "agent": agent_name,
        "enabled": config.enabled
    }

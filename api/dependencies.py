"""Dependency injection setup for FastAPI."""
from fastapi import Depends
from typing import Optional

# Global dependencies (will be set in main.py)
_exchange = None
_notification_dispatcher = None
_agents_registry = {}


def set_dependencies(exchange, notification_dispatcher, agents_registry):
    """Set global dependencies (called from main.py)."""
    global _exchange, _notification_dispatcher, _agents_registry
    _exchange = exchange
    _notification_dispatcher = notification_dispatcher
    _agents_registry = agents_registry


async def get_exchange():
    """Dependency to get exchange instance."""
    return _exchange


async def get_notification_dispatcher():
    """Dependency to get notification dispatcher."""
    return _notification_dispatcher


async def get_agents():
    """Dependency to get agents registry."""
    return _agents_registry


async def get_agent(agent_name: str):
    """Dependency to get a specific agent."""
    agent = _agents_registry.get(agent_name)
    if not agent:
        raise ValueError(f"Agent {agent_name} not found")
    return agent


# Specific agent dependencies for FastAPI
async def get_signal_detection_agent():
    """Dependency to get signal detection agent."""
    return await get_agent("signal_detection")


async def get_risk_management_agent():
    """Dependency to get risk management agent."""
    return await get_agent("risk_management")


async def get_market_analysis_agent():
    """Dependency to get market analysis agent."""
    return await get_agent("market_analysis")


class AgentGetter:
    """Helper class to get agent by name from path parameter."""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name

    async def __call__(self):
        """Get the agent."""
        return await get_agent(self.agent_name)

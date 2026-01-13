"""Tests for BaseAgent LLM functionality."""
import pytest
from schemas.agent import AgentConfig


@pytest.mark.asyncio
async def test_agent_initialization():
    """Test that agents initialize correctly."""
    from agents.base import BaseAgent

    config = AgentConfig(
        agent_id="test_agent",
        agent_name="Test Agent",
        enabled=True
    )

    agent = BaseAgent(config=config, enable_llm=False)

    assert agent.config.agent_id == "test_agent"
    assert agent.config.enabled == True
    assert agent.state.is_running == False


@pytest.mark.asyncio
async def test_agent_llm_disabled():
    """Test agent behavior when LLM is disabled."""
    from agents.base import BaseAgent
    from schemas.agent import AgentConfig

    # Create a minimal test agent
    class TestAgent(BaseAgent):
        async def run(self, input_data=None):
            return "test_result"

        async def validate_input(self, input_data=None):
            return True

    config = AgentConfig(
        agent_id="test_agent",
        agent_name="Test Agent",
        enabled=True
    )

    agent = TestAgent(config=config, enable_llm=False)
    await agent.initialize()

    # LLM should be disabled
    assert agent.enable_llm == False
    assert agent.llm_client is None

    # Cleanup
    await agent.cleanup()


@pytest.mark.asyncio
async def test_agent_state_management():
    """Test that agent state is managed correctly."""
    from agents.base import BaseAgent
    from schemas.agent import AgentConfig

    class TestAgent(BaseAgent):
        async def run(self, input_data=None):
            return "test_result"

        async def validate_input(self, input_data=None):
            return True

    config = AgentConfig(
        agent_id="test_agent",
        agent_name="Test Agent",
        enabled=True,
        max_retries=2
    )

    agent = TestAgent(config=config, enable_llm=False)
    await agent.initialize()

    # Execute agent
    result = await agent.execute()

    # Check state updates
    assert agent.state.last_run is not None
    assert agent.state.last_success is not None
    assert agent.state.error_count == 0
    assert result == "test_result"

    # Cleanup
    await agent.cleanup()

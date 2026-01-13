"""Base agent abstract class that all agents must inherit from."""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Generic, TypeVar
from datetime import datetime
import logging
import json

from openai import AsyncOpenAI
from schemas.agent import AgentConfig, AgentState
from core.config import get_settings


# Generic type for agent input/output
TInput = TypeVar('TInput')
TOutput = TypeVar('TOutput')


class BaseAgent(ABC, Generic[TInput, TOutput]):
    """
    Abstract base class for all trading agents.

    All agents must inherit from this class and implement the required methods.
    This ensures consistent agent lifecycle and behavior.

    Now includes LLM capabilities for AI-driven analysis.
    """

    def __init__(
        self,
        config: AgentConfig,
        logger: Optional[logging.Logger] = None,
        enable_llm: bool = True
    ):
        self.config = config
        self.state = AgentState(
            agent_id=config.agent_id,
            is_running=False
        )
        self.logger = logger or logging.getLogger(f"agent.{config.agent_name}")

        # Initialize LLM client
        self.enable_llm = enable_llm
        self.llm_client: Optional[AsyncOpenAI] = None
        self.settings = get_settings()

    async def _initialize_llm(self) -> None:
        """Initialize the LLM client if enabled and configured."""
        if not self.enable_llm:
            self.logger.info("LLM is disabled for this agent")
            return

        if not self.settings.llm_api_key:
            self.logger.warning("LLM API key not configured, LLM features will be disabled")
            self.enable_llm = False
            return

        try:
            self.llm_client = AsyncOpenAI(
                api_key=self.settings.llm_api_key,
                base_url=self.settings.llm_base_url,
                timeout=self.settings.llm_timeout
            )
            self.logger.info(
                f"LLM client initialized: {self.settings.llm_model} "
                f"(temp={self.settings.llm_temperature})"
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize LLM client: {str(e)}")
            self.enable_llm = False

    async def call_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_format: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Call the LLM (Qwen) with a prompt.

        Args:
            prompt: The user prompt to send to the LLM
            system_prompt: Optional system prompt to set context
            response_format: Optional response format (e.g., {"type": "json_object"})

        Returns:
            str: The LLM's response text

        Raises:
            RuntimeError: If LLM is not enabled or not configured
            Exception: If the LLM call fails
        """
        if not self.enable_llm or not self.llm_client:
            raise RuntimeError("LLM is not enabled or not configured")

        messages = []

        # Add system prompt if provided
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Add user prompt
        messages.append({"role": "user", "content": prompt})

        try:
            self.logger.debug(f"Calling LLM with prompt length: {len(prompt)}")

            response = await self.llm_client.chat.completions.create(
                model=self.settings.llm_model,
                messages=messages,
                temperature=self.settings.llm_temperature,
                max_tokens=self.settings.llm_max_tokens,
                response_format=response_format
            )

            result = response.choices[0].message.content
            self.logger.debug(f"LLM response length: {len(result) if result else 0}")

            return result or ""

        except Exception as e:
            self.logger.error(f"LLM call failed: {str(e)}")
            raise

    async def call_llm_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Call the LLM and parse the response as JSON.

        This is a convenience method for LLM calls that expect JSON responses.

        Args:
            prompt: The user prompt to send to the LLM
            system_prompt: Optional system prompt to set context

        Returns:
            Dict[str, Any]: Parsed JSON response

        Raises:
            ValueError: If the response is not valid JSON
            Exception: If the LLM call fails
        """
        # Request JSON format
        response = await self.call_llm(
            prompt=prompt,
            system_prompt=system_prompt,
            response_format={"type": "json_object"}
        )

        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM response as JSON: {response}")
            raise ValueError(f"LLM response is not valid JSON: {str(e)}")

    @abstractmethod
    async def run(self, input_data: Optional[TInput] = None) -> TOutput:
        """
        Main execution method for the agent.

        This method must be implemented by all agents and contains the core logic.
        It should be async to support non-blocking operations.

        Args:
            input_data: Optional input data for the agent execution

        Returns:
            TOutput: The result of the agent execution

        Raises:
            Exception: If the agent execution fails
        """
        pass

    @abstractmethod
    async def validate_input(self, input_data: Optional[TInput] = None) -> bool:
        """
        Validate input data before execution.

        Args:
            input_data: Input data to validate

        Returns:
            bool: True if valid, False otherwise
        """
        pass

    async def initialize(self) -> None:
        """
        Initialize the agent (override if needed).

        Called once before the agent starts running.
        Use this for setup operations like connecting to services.
        """
        self.logger.info(f"Initializing agent: {self.config.agent_name}")
        await self._initialize_llm()
        # Subclasses can override for custom initialization

    async def cleanup(self) -> None:
        """
        Cleanup agent resources (override if needed).

        Called when the agent is stopping.
        Use this for cleanup operations like closing connections.
        """
        self.logger.info(f"Cleaning up agent: {self.config.agent_name}")

        # Close LLM client
        if self.llm_client:
            await self.llm_client.close()
            self.llm_client = None

        # Subclasses can override for custom cleanup

    async def execute(self, input_data: Optional[TInput] = None) -> TOutput:
        """
        Execute the agent with error handling and state management.

        This is the main entry point that wraps the run() method
        with error handling and state updates.

        Args:
            input_data: Optional input data for execution

        Returns:
            TOutput: The result of agent execution

        Raises:
            RuntimeError: If the agent is disabled
            ValueError: If input validation fails
            Exception: If execution fails after retries
        """
        if not self.config.enabled:
            self.logger.warning(f"Agent {self.config.agent_name} is disabled")
            raise RuntimeError(f"Agent {self.config.agent_name} is disabled")

        # Validate input
        if not await self.validate_input(input_data):
            raise ValueError("Invalid input data")

        # Execute with retry logic
        for attempt in range(self.config.max_retries):
            try:
                self.state.is_running = True
                result = await self.run(input_data)

                # Update success state
                self.state.last_success = datetime.utcnow()
                self.state.error_count = 0
                self.state.is_running = False

                return result

            except Exception as e:
                self.state.error_count += 1
                self.state.last_error = str(e)
                self.logger.error(
                    f"Agent {self.config.agent_name} failed (attempt {attempt + 1}): {str(e)}"
                )

                if attempt >= self.config.max_retries - 1:
                    self.state.is_running = False
                    raise
            finally:
                self.state.last_run = datetime.utcnow()

    def get_state(self) -> AgentState:
        """Get the current state of the agent."""
        return self.state

    def get_config(self) -> AgentConfig:
        """Get the agent configuration."""
        return self.config

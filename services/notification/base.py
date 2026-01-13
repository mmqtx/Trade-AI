"""Base notification service interface."""
from abc import ABC, abstractmethod


class BaseNotificationService(ABC):
    """Abstract notification service."""

    @abstractmethod
    async def send_message(self, message: str) -> bool:
        """Send a text message."""
        pass

    @abstractmethod
    async def send_formatted_message(self, **kwargs) -> bool:
        """Send a formatted message."""
        pass

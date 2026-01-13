"""Notification dispatcher for coordinating multiple notification channels."""
from typing import List, Optional
import logging

from .telegram import TelegramNotificationService
from schemas.common import Signal, RiskAssessment
from schemas.market import MarketAnalysis


class NotificationDispatcher:
    """
    Central dispatcher for notifications.

    This class coordinates sending notifications through various channels.
    It makes it easy to add new notification channels in the future.
    """

    def __init__(self, services: Optional[List] = None):
        self.services = services or []
        self.logger = logging.getLogger("services.dispatcher")

    async def initialize(self) -> None:
        """Initialize all notification services."""
        for service in self.services:
            if hasattr(service, 'initialize'):
                await service.initialize()
        self.logger.info(f"Initialized {len(self.services)} notification services")

    async def send_signal_notification(self, signal: Signal) -> bool:
        """Send a signal notification through all services."""
        success = False
        for service in self.services:
            try:
                result = await service.send_formatted_message(
                    message_type="signal",
                    signal=signal
                )
                if result:
                    success = True
            except Exception as e:
                self.logger.error(f"Error sending signal notification: {str(e)}")
        return success

    async def send_risk_assessment_notification(self, assessment: RiskAssessment) -> bool:
        """Send a risk assessment notification through all services."""
        success = False
        for service in self.services:
            try:
                result = await service.send_formatted_message(
                    message_type="risk_assessment",
                    assessment=assessment
                )
                if result:
                    success = True
            except Exception as e:
                self.logger.error(f"Error sending risk assessment notification: {str(e)}")
        return success

    async def send_market_summary(self, analyses: List[MarketAnalysis]) -> bool:
        """Send a market summary notification through all services."""
        success = False
        for service in self.services:
            try:
                result = await service.send_formatted_message(
                    message_type="market_summary",
                    analyses=analyses
                )
                if result:
                    success = True
            except Exception as e:
                self.logger.error(f"Error sending market summary: {str(e)}")
        return success

    async def send_custom_message(self, message: str) -> bool:
        """Send a custom message through all services."""
        success = False
        for service in self.services:
            try:
                result = await service.send_message(message)
                if result:
                    success = True
            except Exception as e:
                self.logger.error(f"Error sending custom message: {str(e)}")
        return success

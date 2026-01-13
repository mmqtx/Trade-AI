"""Pytest configuration and fixtures."""
import pytest
from decimal import Decimal
from datetime import datetime
from unittest.mock import Mock, AsyncMock

from schemas.common import Signal, SignalType


@pytest.fixture
async def mock_exchange():
    """Mock exchange for testing."""
    exchange = Mock()
    exchange.get_ticker = AsyncMock()
    exchange.get_candles = AsyncMock()
    exchange.get_account_balance = AsyncMock(return_value={"USDT": Decimal("10000")})

    # Mock ticker data
    mock_ticker = Mock()
    mock_ticker.price = Decimal("50000")
    mock_ticker.volume = Decimal("10000000")
    mock_ticker.change_24h = Decimal("2.5")
    exchange.get_ticker.return_value = mock_ticker

    # Mock candle data
    exchange.get_candles.return_value = []

    return exchange


@pytest.fixture
def mock_notification_dispatcher():
    """Mock notification dispatcher for testing."""
    dispatcher = Mock()
    dispatcher.send_signal_notification = AsyncMock(return_value=True)
    dispatcher.send_risk_assessment_notification = AsyncMock(return_value=True)
    dispatcher.send_market_summary = AsyncMock(return_value=True)
    return dispatcher


@pytest.fixture
def sample_signal():
    """Sample signal for testing."""
    return Signal(
        id="test_signal_1",
        symbol="BTCUSDT",
        signal_type=SignalType.BUY,
        price=Decimal("50000"),
        confidence=0.85,
        timestamp=datetime.utcnow(),
        reason="Test signal",
        metadata={"test": True}
    )

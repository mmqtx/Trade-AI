"""Risk Management Agent - Evaluates trading signals and manages risk."""
import json
from typing import Optional
from decimal import Decimal
from datetime import datetime
import logging

from agents.base import BaseAgent
from schemas.agent import AgentConfig
from schemas.common import Signal, RiskAssessment, RiskLevel
from core.exchange.base import BaseExchange


class RiskManagementAgent(BaseAgent[Signal, RiskAssessment]):
    """
    Agent for managing trading risk.

    This agent evaluates signals and determines appropriate position sizing,
    stop-loss, and take-profit levels using LLM-enhanced risk analysis.
    """

    def __init__(
        self,
        config: AgentConfig,
        exchange: BaseExchange
    ):
        super().__init__(config)
        self.exchange = exchange

        # Extract agent-specific config
        self.max_position_size = Decimal(str(config.config.get("max_position_size", "1000")))
        self.max_daily_loss = Decimal(str(config.config.get("max_daily_loss", "100")))
        self.max_risk_per_trade = Decimal(str(config.config.get("max_risk_per_trade", "0.02")))
        self.stop_loss_percentage = Decimal(str(config.config.get("stop_loss_percentage", "0.05")))
        self.take_profit_percentage = Decimal(str(config.config.get("take_profit_percentage", "0.10")))

        self.daily_loss = Decimal("0")

    async def validate_input(self, input_data: Optional[Signal] = None) -> bool:
        """Validate that input is a Signal."""
        return input_data is not None and isinstance(input_data, Signal)

    async def run(self, input_data: Optional[Signal] = None) -> RiskAssessment:
        """
        Evaluate risk for a trading signal.

        Args:
            input_data: Trading signal to evaluate

        Returns:
            Risk assessment with recommendations
        """
        if not input_data:
            raise ValueError("Signal input is required")

        self.logger.info(f"Evaluating risk for signal: {input_data.id}")

        # Get account balance
        try:
            balances = await self.exchange.get_account_balance()
            total_balance = balances.get('USDT', Decimal('0'))
        except Exception as e:
            self.logger.error(f"Failed to get account balance: {str(e)}")
            total_balance = Decimal('10000')  # Fallback default

        # Use LLM for enhanced risk assessment
        assessment = await self._assess_with_llm(input_data, total_balance)

        self.state.metrics["assessments"] = self.state.metrics.get("assessments", 0) + 1
        return assessment

    async def _assess_with_llm(
        self,
        signal: Signal,
        total_balance: Decimal
    ) -> RiskAssessment:
        """
        Use LLM to perform enhanced risk assessment.
        """
        # Prepare context for LLM
        context = {
            "signal": {
                "symbol": signal.symbol,
                "signal_type": signal.signal_type.value,
                "price": str(signal.price),
                "confidence": signal.confidence,
                "reasoning": signal.reason
            },
            "portfolio": {
                "total_balance_usdt": str(total_balance),
                "max_position_size": str(self.max_position_size),
                "max_risk_per_trade": str(self.max_risk_per_trade),
                "current_daily_loss": str(self.daily_loss),
                "max_daily_loss": str(self.max_daily_loss)
            },
            "risk_parameters": {
                "stop_loss_percentage": str(self.stop_loss_percentage),
                "take_profit_percentage": str(self.take_profit_percentage)
            }
        }

        system_prompt = """You are an expert risk manager for cryptocurrency trading. Your job is to evaluate trading signals and determine appropriate risk parameters.

Consider:
1. The signal's confidence level and reasoning
2. Portfolio size and risk tolerance
3. Position sizing relative to portfolio
4. Stop-loss and take-profit levels
5. Risk/reward ratio

Respond with a JSON object containing:
- risk_level: "LOW", "MEDIUM", "HIGH", or "CRITICAL"
- approved: boolean (true if risk is acceptable)
- position_size_usdt: recommended position size in USDT
- stop_loss_price: stop-loss price level
- take_profit_price: take-profit price level
- risk_reward_ratio: calculated risk/reward ratio
- reasoning: detailed explanation of your risk assessment (3-4 sentences)

Be conservative. If confidence is low (<0.6) or daily loss limits are approached, reject the trade."""

        user_prompt = f"""Assess the risk for this trading signal:

{json.dumps(context, indent=2)}

Provide your risk assessment in JSON format."""

        try:
            # Call LLM
            response = await self.call_llm_json(
                prompt=user_prompt,
                system_prompt=system_prompt
            )

            # Parse response
            risk_level_str = response.get("risk_level", "MEDIUM").upper()
            approved = bool(response.get("approved", False))
            position_size = Decimal(str(response.get("position_size_usdt", "100")))
            stop_loss = Decimal(str(response.get("stop_loss_price", signal.price * 0.95)))
            take_profit = Decimal(str(response.get("take_profit_price", signal.price * 1.10)))
            risk_reward_ratio = float(response.get("risk_reward_ratio", 2.0))
            reasoning = response.get("reasoning", "LLM-generated risk assessment")

            # Validate and clamp values
            if risk_level_str not in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]:
                risk_level_str = "MEDIUM"

            position_size = min(position_size, self.max_position_size)
            position_size = min(position_size, total_balance * self.max_risk_per_trade)

            # Create assessment
            assessment = RiskAssessment(
                signal_id=signal.id,
                risk_level=RiskLevel[risk_level_str],
                approved=approved,
                position_size=position_size,
                stop_loss=stop_loss,
                take_profit=take_profit,
                risk_reward_ratio=risk_reward_ratio,
                timestamp=datetime.utcnow(),
                reasoning=reasoning
            )

            return assessment

        except Exception as e:
            self.logger.error(f"LLM risk assessment failed: {str(e)}")
            # Fallback to rule-based assessment
            return await self._fallback_assessment(signal, total_balance)

    async def _fallback_assessment(
        self,
        signal: Signal,
        total_balance: Decimal
    ) -> RiskAssessment:
        """
        Fallback to rule-based risk assessment.
        """
        # Calculate position size based on confidence
        risk_amount = total_balance * self.max_risk_per_trade
        position_size = risk_amount * Decimal(str(signal.confidence))
        position_size = min(position_size, self.max_position_size)

        # Calculate stop-loss and take-profit
        stop_loss_price = signal.price * (1 - self.stop_loss_percentage)
        take_profit_price = signal.price * (1 + self.take_profit_percentage)

        # Determine risk level
        position_ratio = position_size / total_balance if total_balance > 0 else Decimal('0')
        if position_ratio > Decimal('0.1') or signal.confidence < 0.3:
            risk_level = RiskLevel.HIGH
        elif position_ratio > Decimal('0.05') or signal.confidence < 0.5:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW

        # Check daily loss limit
        if self.daily_loss >= self.max_daily_loss:
            risk_level = RiskLevel.CRITICAL
            approved = False
        else:
            approved = risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]

        # Calculate risk/reward ratio
        risk = abs(signal.price - stop_loss_price)
        reward = abs(take_profit_price - signal.price)
        risk_reward_ratio = float(reward / risk) if risk > 0 else 0.0

        # Generate reasoning
        reasoning = (
            f"Risk Level: {risk_level.value}. "
            f"Position size: ${position_size} ({position_ratio*100:.2f}% of portfolio). "
            f"Stop-loss at {self.stop_loss_percentage*100}%, "
            f"Take-profit at {self.take_profit_percentage*100}%."
        )

        assessment = RiskAssessment(
            signal_id=signal.id,
            risk_level=risk_level,
            approved=approved,
            position_size=position_size,
            stop_loss=stop_loss_price,
            take_profit=take_profit_price,
            risk_reward_ratio=risk_reward_ratio,
            timestamp=datetime.utcnow(),
            reasoning=reasoning
        )

        return assessment

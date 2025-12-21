#!/usr/bin/env python3
"""
AI Trade Control and Validation Agent
Uses OpenAI GPT to analyze, validate, and control trading decisions
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from decimal import Decimal

from openai import OpenAI

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TradeDecision(Enum):
    """Trade validation decisions"""
    APPROVED = "approved"
    REJECTED = "rejected"
    REQUIRES_REVIEW = "requires_review"
    PENDING = "pending"


class RiskLevel(Enum):
    """Risk assessment levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class TradeRequest:
    """Incoming trade request for validation"""
    trade_id: str
    token_in: str
    token_out: str
    amount_in: float
    expected_amount_out: float
    chain: str
    strategy_type: str
    gas_estimate: float
    timestamp: str
    source_protocol: Optional[str] = None
    target_protocol: Optional[str] = None
    slippage_tolerance: float = 0.5
    deadline_seconds: int = 300


@dataclass
class ValidationResult:
    """Result of AI trade validation"""
    trade_id: str
    decision: TradeDecision
    risk_level: RiskLevel
    confidence_score: float
    profit_estimate: float
    risk_factors: List[str]
    recommendations: List[str]
    explanation: str
    validated_at: str
    ai_model: str


class AITradeAgent:
    """
    AI-powered Trade Control and Validation Agent
    Uses OpenAI GPT to analyze and validate trading opportunities
    """

    def __init__(self):
        """Initialize the AI Trade Agent"""
        self.client = OpenAI()
        self.model = "gpt-4o-mini"
        self.validation_history: List[ValidationResult] = []
        self.total_validated = 0
        self.total_approved = 0
        self.total_rejected = 0

        # Risk thresholds
        self.max_trade_amount = 100000  # Max trade amount in USD
        self.min_profit_threshold = 0.5  # Min 0.5% profit
        self.max_slippage = 2.0  # Max 2% slippage
        self.max_gas_ratio = 0.1  # Max 10% of profit for gas

        logger.info("AI Trade Agent initialized with OpenAI integration")

    def _build_validation_prompt(self, trade: TradeRequest) -> str:
        """Build the validation prompt for OpenAI"""
        return f"""You are an expert DeFi trading validator AI agent. Analyze the following trade request and provide a detailed validation assessment.

TRADE REQUEST:
- Trade ID: {trade.trade_id}
- Token In: {trade.token_in}
- Token Out: {trade.token_out}
- Amount In: {trade.amount_in}
- Expected Amount Out: {trade.expected_amount_out}
- Chain: {trade.chain}
- Strategy Type: {trade.strategy_type}
- Gas Estimate: {trade.gas_estimate}
- Source Protocol: {trade.source_protocol or 'N/A'}
- Target Protocol: {trade.target_protocol or 'N/A'}
- Slippage Tolerance: {trade.slippage_tolerance}%
- Deadline: {trade.deadline_seconds} seconds

VALIDATION CRITERIA:
1. Profit Potential: Is the expected profit worth the risk and gas costs?
2. Risk Assessment: What are the potential risks (slippage, MEV, liquidity, etc.)?
3. Gas Efficiency: Is the gas cost reasonable relative to expected profit?
4. Market Conditions: Consider typical DeFi market risks
5. Strategy Validity: Is this a valid arbitrage/trading strategy?

Provide your analysis in the following JSON format:
{{
    "decision": "approved" | "rejected" | "requires_review",
    "risk_level": "low" | "medium" | "high" | "critical",
    "confidence_score": 0.0-1.0,
    "profit_estimate_percent": number,
    "risk_factors": ["list", "of", "risk", "factors"],
    "recommendations": ["list", "of", "recommendations"],
    "explanation": "detailed explanation of your decision"
}}

Respond ONLY with the JSON object, no additional text."""

    def _parse_ai_response(self, response_text: str, trade_id: str) -> ValidationResult:
        """Parse the AI response into a ValidationResult"""
        try:
            # Clean the response (remove markdown code blocks if present)
            clean_response = response_text.strip()
            if clean_response.startswith("```"):
                clean_response = clean_response.split("```")[1]
                if clean_response.startswith("json"):
                    clean_response = clean_response[4:]
            clean_response = clean_response.strip()

            data = json.loads(clean_response)

            return ValidationResult(
                trade_id=trade_id,
                decision=TradeDecision(data.get("decision", "requires_review")),
                risk_level=RiskLevel(data.get("risk_level", "medium")),
                confidence_score=float(data.get("confidence_score", 0.5)),
                profit_estimate=float(data.get("profit_estimate_percent", 0.0)),
                risk_factors=data.get("risk_factors", []),
                recommendations=data.get("recommendations", []),
                explanation=data.get("explanation", "No explanation provided"),
                validated_at=datetime.utcnow().isoformat(),
                ai_model=self.model
            )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Failed to parse AI response: {e}")
            return ValidationResult(
                trade_id=trade_id,
                decision=TradeDecision.REQUIRES_REVIEW,
                risk_level=RiskLevel.HIGH,
                confidence_score=0.0,
                profit_estimate=0.0,
                risk_factors=["Failed to parse AI response"],
                recommendations=["Manual review required"],
                explanation=f"AI response parsing failed: {str(e)}",
                validated_at=datetime.utcnow().isoformat(),
                ai_model=self.model
            )

    def validate_trade(self, trade: TradeRequest) -> ValidationResult:
        """
        Validate a trade request using AI analysis
        
        Args:
            trade: TradeRequest object containing trade details
            
        Returns:
            ValidationResult with decision, risk assessment, and recommendations
        """
        logger.info(f"Validating trade: {trade.trade_id}")

        # Pre-validation checks
        pre_check_issues = self._pre_validation_checks(trade)
        if pre_check_issues:
            return ValidationResult(
                trade_id=trade.trade_id,
                decision=TradeDecision.REJECTED,
                risk_level=RiskLevel.HIGH,
                confidence_score=1.0,
                profit_estimate=0.0,
                risk_factors=pre_check_issues,
                recommendations=["Fix the identified issues before resubmitting"],
                explanation="Trade failed pre-validation checks",
                validated_at=datetime.utcnow().isoformat(),
                ai_model="pre-validation"
            )

        # Build prompt and call AI
        prompt = self._build_validation_prompt(trade)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert DeFi trading validator AI. Provide accurate, conservative risk assessments for trading opportunities. Always prioritize capital preservation."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1000
            )

            ai_response = response.choices[0].message.content
            result = self._parse_ai_response(ai_response, trade.trade_id)

        except Exception as e:
            logger.error(f"AI validation failed: {e}")
            result = ValidationResult(
                trade_id=trade.trade_id,
                decision=TradeDecision.REQUIRES_REVIEW,
                risk_level=RiskLevel.HIGH,
                confidence_score=0.0,
                profit_estimate=0.0,
                risk_factors=[f"AI service error: {str(e)}"],
                recommendations=["Manual review required due to AI service error"],
                explanation=f"AI validation service encountered an error: {str(e)}",
                validated_at=datetime.utcnow().isoformat(),
                ai_model=self.model
            )

        # Update statistics
        self.total_validated += 1
        if result.decision == TradeDecision.APPROVED:
            self.total_approved += 1
        elif result.decision == TradeDecision.REJECTED:
            self.total_rejected += 1

        self.validation_history.append(result)
        logger.info(f"Trade {trade.trade_id} validated: {result.decision.value}")

        return result

    def _pre_validation_checks(self, trade: TradeRequest) -> List[str]:
        """Perform basic pre-validation checks"""
        issues = []

        # Check trade amount
        if trade.amount_in <= 0:
            issues.append("Invalid trade amount (must be positive)")

        if trade.amount_in > self.max_trade_amount:
            issues.append(f"Trade amount exceeds maximum ({self.max_trade_amount})")

        # Check slippage
        if trade.slippage_tolerance > self.max_slippage:
            issues.append(f"Slippage tolerance too high ({trade.slippage_tolerance}% > {self.max_slippage}%)")

        # Check expected output
        if trade.expected_amount_out <= 0:
            issues.append("Invalid expected output amount")

        # Check gas ratio
        if trade.expected_amount_out > 0:
            profit = trade.expected_amount_out - trade.amount_in
            if profit > 0 and trade.gas_estimate > 0:
                gas_ratio = trade.gas_estimate / profit
                if gas_ratio > self.max_gas_ratio:
                    issues.append(f"Gas cost too high relative to profit ({gas_ratio:.2%})")

        return issues

    def batch_validate(self, trades: List[TradeRequest]) -> List[ValidationResult]:
        """
        Validate multiple trades in batch
        
        Args:
            trades: List of TradeRequest objects
            
        Returns:
            List of ValidationResult objects
        """
        results = []
        for trade in trades:
            result = self.validate_trade(trade)
            results.append(result)
        return results

    def get_approval_rate(self) -> float:
        """Get the current approval rate"""
        if self.total_validated == 0:
            return 0.0
        return self.total_approved / self.total_validated

    def get_statistics(self) -> Dict:
        """Get agent statistics"""
        return {
            "total_validated": self.total_validated,
            "total_approved": self.total_approved,
            "total_rejected": self.total_rejected,
            "total_pending_review": self.total_validated - self.total_approved - self.total_rejected,
            "approval_rate": self.get_approval_rate(),
            "model": self.model,
            "last_validation": self.validation_history[-1].validated_at if self.validation_history else None
        }

    def analyze_market_conditions(self, chain: str) -> Dict:
        """
        Analyze current market conditions for a chain
        
        Args:
            chain: Blockchain network name
            
        Returns:
            Dict with market analysis
        """
        prompt = f"""Analyze the current DeFi market conditions for the {chain} blockchain.

Consider:
1. General market volatility
2. Gas prices and network congestion
3. Liquidity conditions
4. MEV activity levels
5. Overall trading risk

Provide your analysis in JSON format:
{{
    "chain": "{chain}",
    "volatility_level": "low" | "medium" | "high",
    "gas_conditions": "favorable" | "normal" | "congested",
    "liquidity_assessment": "good" | "moderate" | "low",
    "mev_risk": "low" | "medium" | "high",
    "overall_trading_risk": "low" | "medium" | "high",
    "recommendation": "proceed" | "caution" | "avoid",
    "summary": "brief summary"
}}

Respond ONLY with the JSON object."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a DeFi market analyst. Provide realistic market condition assessments based on typical conditions for the specified blockchain."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.5,
                max_tokens=500
            )

            response_text = response.choices[0].message.content.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            response_text = response_text.strip()

            return json.loads(response_text)

        except Exception as e:
            logger.error(f"Market analysis failed: {e}")
            return {
                "chain": chain,
                "error": str(e),
                "recommendation": "caution",
                "summary": "Unable to analyze market conditions"
            }

    def generate_trade_strategy(
        self,
        token_pair: str,
        amount: float,
        chain: str
    ) -> Dict:
        """
        Generate an optimal trading strategy for a token pair
        
        Args:
            token_pair: Token pair (e.g., "ETH/USDC")
            amount: Trade amount
            chain: Blockchain network
            
        Returns:
            Dict with strategy recommendation
        """
        prompt = f"""Generate an optimal DeFi trading strategy for:
- Token Pair: {token_pair}
- Amount: {amount}
- Chain: {chain}

Provide a detailed strategy in JSON format:
{{
    "token_pair": "{token_pair}",
    "recommended_strategy": "arbitrage" | "market_making" | "momentum" | "mean_reversion",
    "entry_conditions": ["list of conditions"],
    "exit_conditions": ["list of conditions"],
    "risk_parameters": {{
        "max_slippage": number,
        "stop_loss_percent": number,
        "take_profit_percent": number
    }},
    "recommended_protocols": ["list of protocols"],
    "estimated_profit_range": {{
        "min_percent": number,
        "max_percent": number
    }},
    "execution_tips": ["list of tips"],
    "warnings": ["list of warnings"]
}}

Respond ONLY with the JSON object."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a DeFi strategy expert. Generate conservative, risk-aware trading strategies."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.4,
                max_tokens=800
            )

            response_text = response.choices[0].message.content.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            response_text = response_text.strip()

            return json.loads(response_text)

        except Exception as e:
            logger.error(f"Strategy generation failed: {e}")
            return {
                "token_pair": token_pair,
                "error": str(e),
                "recommended_strategy": "none",
                "warnings": ["Strategy generation failed"]
            }


# Global agent instance
_agent_instance: Optional[AITradeAgent] = None


def get_agent() -> AITradeAgent:
    """Get or create the global AI Trade Agent instance"""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = AITradeAgent()
    return _agent_instance


# Example usage and testing
if __name__ == "__main__":
    # Create agent
    agent = AITradeAgent()

    # Create test trade
    test_trade = TradeRequest(
        trade_id="test-001",
        token_in="USDC",
        token_out="ETH",
        amount_in=1000.0,
        expected_amount_out=0.45,
        chain="ethereum",
        strategy_type="arbitrage",
        gas_estimate=5.0,
        timestamp=datetime.utcnow().isoformat(),
        source_protocol="Uniswap",
        target_protocol="Sushiswap",
        slippage_tolerance=0.5,
        deadline_seconds=300
    )

    print("=" * 60)
    print("AI Trade Validation Agent - Test")
    print("=" * 60)

    # Validate trade
    print("\nValidating test trade...")
    result = agent.validate_trade(test_trade)

    print(f"\nDecision: {result.decision.value.upper()}")
    print(f"Risk Level: {result.risk_level.value}")
    print(f"Confidence: {result.confidence_score:.2%}")
    print(f"Profit Estimate: {result.profit_estimate:.2f}%")
    print(f"\nRisk Factors:")
    for factor in result.risk_factors:
        print(f"  - {factor}")
    print(f"\nRecommendations:")
    for rec in result.recommendations:
        print(f"  - {rec}")
    print(f"\nExplanation: {result.explanation}")

    # Get statistics
    print("\n" + "=" * 60)
    print("Agent Statistics:")
    stats = agent.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")

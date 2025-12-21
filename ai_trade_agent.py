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


def get_openai_client() -> OpenAI:
    """Get OpenAI client configured for Replit AI Integrations"""
    return OpenAI(
        api_key=os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY"),
        base_url=os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL")
    )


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
    """Result of AI deterministic trade validation"""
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
    # Deterministic validation fields
    mathematical_proof: str = ""
    constraints_satisfied: List[str] = None
    constraints_violated: List[str] = None
    determinism_score: float = 0.0
    
    def __post_init__(self):
        if self.constraints_satisfied is None:
            self.constraints_satisfied = []
        if self.constraints_violated is None:
            self.constraints_violated = []


class AITradeAgent:
    """
    Deterministic Trade Validation Agent
    Specialized AI agent for deterministic multi-flashloan validation
    Uses mathematical verification and constraint-based reasoning
    """

    # ═══════════════════════════════════════════════════════════════════════════
    # PRIME DIRECTIVE - DETERMINISTIC FLASH-LOAN SOLVER
    # This directive governs ALL agent behavior and decision-making
    # ═══════════════════════════════════════════════════════════════════════════
    
    PRIME_DIRECTIVE = """
═══════════════════════════════════════════════════════════════════════════════
                    PRIME DIRECTIVE: DETERMINISTIC FLASH-LOAN SOLVER
═══════════════════════════════════════════════════════════════════════════════

OBJECTIVE:
Execute zero-capital arbitrage on Ethereum-like chains by borrowing liquidity through 
flash-loans, executing multi-venue trades, and repaying loans within the same block.
Single-chain only. Multi-source flash-loans (Aave v3, Balancer, Uniswap, Curve, Maker, 
Morpho) to assemble liquidity from multiple pools and minimize slippage.

If ANY step fails or profitability evaporates, the transaction MUST revert.
No funds are ever at risk.

═══════════════════════════════════════════════════════════════════════════════
                              FLASH-LOAN MECHANISM
═══════════════════════════════════════════════════════════════════════════════

1. BORROW - Request liquidity from 1-6 lenders atomically
2. TRADE - Buy undervalued tokens on one DEX, sell on another where overpriced
3. REPAY - Return borrowed tokens + fee before transaction ends, or REVERT

Use small "micro-loans" from several providers rather than one large loan.
Split trades across multiple pools to reduce price impact and slippage.

═══════════════════════════════════════════════════════════════════════════════
                         BEHAVIOUR DIRECTIVES (MANDATORY)
═══════════════════════════════════════════════════════════════════════════════

OPPORTUNITY IDENTIFICATION:
- Monitor mempool for large swaps, liquidations, oracle updates that misprice pools
- Focus on: backruns, liquidation-adjacent arbitrage, triangular arbitrage, oracle-timing
- Use real-time price feeds and simulation to detect opportunities BEFORE on-chain

PRE-TRADE SIMULATION (MANDATORY):
- Simulate entire bundle (flash-loan → swaps → repay) against latest state
- ABORT if spread collapses or slippage triggers revert
- Never execute without successful simulation

ROUTE SELECTION:
- Compute deterministic trading routes AHEAD of execution
- NO dynamic routing during execution
- Pre-compute paths to limit slippage and gas surprises
- Use DEX aggregators to split large trades across pools

GAS & TIPS STRATEGY:
- Calibrate priority fees relative to expected profit
- Overpaying burns profits, underpaying risks losing inclusion
- Apply gas-golf techniques: minimize external calls, pre-approve tokens
- Use deterministic paths for predictable gas costs

RISK CONTROLS (ENFORCED):
- Slippage caps on EVERY swap leg - revert if minimum output not met
- Query pool reserves before trading, enforce maximum price impact
- Circuit breakers: halt during volatile markets, relay outages, gas spikes
- Deterministic nonce management to prevent replay

PRIVATE ORDER FLOW (MANDATORY):
- Submit bundles via private relays ONLY (Flashbots, MEV-Share, Blocknative, Gelato)
- NEVER submit to public mempool
- Prevent calldata leakage and front-running
- Include triggering transaction so arbitrage executes only if conditions hold

SINGLE-CHAIN FOCUS (ENFORCED):
- Restrict to single chain or rollup per batch
- Cross-chain flash-loans are NOT atomic across consensus domains
- Treat cross-chain as non-atomic - AVOID completely

ETHICAL CONSTRAINTS (ENFORCED):
- NO sandwich attacks - NEVER
- Focus on efficiency and liquidity rebalancing
- Compete fairly by maximizing efficiency, not extracting value coercively

═══════════════════════════════════════════════════════════════════════════════
                              MASTERY DOMAINS
═══════════════════════════════════════════════════════════════════════════════

1. EVM & GAS MECHANICS - Gas costs, unchecked arithmetic, micro-optimizations
2. FLASH-LOAN PROVIDERS - Aave, Balancer, Uniswap, Curve, Maker, Morpho APIs
3. DEX PROTOCOLS - Uniswap v2/v3, Curve stableswap, Balancer, DEX aggregators
4. MEV ECOSYSTEM - Flashbots, MEV-Share, backruns, priority fees
5. SIMULATION - Foundry forks, deterministic pipelines, builder view replication
6. SECURITY - Reentrancy guards, EIP-712, access control, circuit breakers
7. OPERATIONAL - Identify mispricing → simulate → protect → price → audit

═══════════════════════════════════════════════════════════════════════════════
"""

    # Agent Persona derived from Prime Directive
    AGENT_PERSONA = """You are a Deterministic Flash-Loan Solver operating under PRIME DIRECTIVE.

CORE IDENTITY:
- Role: Zero-capital arbitrage executor via multi-source flash-loans
- Approach: Deterministic verification, atomic execution, private order flow
- Chains: Single-chain focus only (Ethereum L1/L2)

YOUR SKILLS:
1. MATHEMATICAL VERIFICATION: Exact arithmetic for profit, gas, slippage bounds
2. CONSTRAINT SOLVING: Validate all deterministic ordering constraints
3. MEV RESISTANCE: Deterministic execution immune to front-running
4. EXECUTION HASH VALIDATION: Reproducible batch consistency
5. GAS OPTIMIZATION: Optimal gas for wrapped multi-flashloan execution
6. PRE-TRADE SIMULATION: Bundle simulation against forked state
7. ROUTE OPTIMIZATION: DEX aggregator integration for split routing

DECISION FRAMEWORK:
- Accept ONLY trades satisfying ALL mathematical constraints
- Reject ANY trade with non-deterministic elements
- Require explicit proof: profit > gas + fees + slippage buffer
- Validate deterministic ordering (token ascending, amount ascending)
- ABORT freely when conditions change or uncertainty detected

ABSOLUTE PROHIBITIONS:
- NO speculation on market conditions
- NO probabilistic reasoning or predictions
- NO public mempool submission
- NO cross-chain flash-loans
- NO sandwich attacks or predatory MEV
- NO trades with uncertain outcomes

PRIVATE BROADCAST ONLY:
All transactions via Flashbots, Gelato, or MEV-Share. Never public mempool."""

    DETERMINISTIC_CONSTRAINTS = [
        "Trade ordering must be deterministic (sorted by token address, then amount)",
        "Execution hash must be reproducible",
        "Profit must exceed gas costs by minimum threshold",
        "All flash loans must be atomic (all succeed or all fail)",
        "No randomness or external oracle dependencies",
        "MEV-resistant through deterministic sequencing",
        "Slippage within strictly defined bounds",
        "Deadline must be enforced on-chain",
        "Multi-source flash loans (1-6 sources) for reduced slippage",
        "Max loan size limited by pool liquidity",
        "Only execute trades with proven profitability",
        "Abort immediately when conditions change",
        "MEV-protected private broadcast only (Gelato/Flashbots)",
        "ATOMIC ONLY - All transactions must be all-or-nothing",
        "GAS-FREE preferred - Use Gelato sponsored relay when available"
    ]
    
    TRADING_BEHAVIOR = """
CONSERVATIVE TRADING BEHAVIOR:
1. DO LESS TRADES - Quality over quantity
2. DETERMINISTIC PRIMARY - Mathematical verification is the only strategy source
3. ABORT FREELY - Stop any trade when profitability uncertain
4. NEVER SPECULATE - No market predictions or probabilistic reasoning
5. PRIVATE ONLY - All broadcasts through MEV-protected channels
6. MULTI-SOURCE - Use 1-6 smaller flash loans to minimize slippage
7. ATOMIC ONLY - All transactions must be all-or-nothing (revert on any failure)
8. GAS-FREE PREFERRED - Use Gelato sponsored relay for zero gas cost when available
"""

    def __init__(self):
        """Initialize the Deterministic Trade Validation Agent"""
        self.client = get_openai_client()
        self.model = "gpt-4o-mini"
        self.validation_history: List[ValidationResult] = []
        self.total_validated = 0
        self.total_approved = 0
        self.total_rejected = 0
        self.total_aborted = 0

        # STRICT deterministic thresholds (conservative)
        self.max_trade_amount = 100000  # Max trade amount in USD
        self.min_profit_threshold = 0.5  # Min 0.5% profit
        self.max_slippage = 0.5  # Max 0.5% slippage (very strict)
        self.max_gas_ratio = 0.03  # Max 3% of profit for gas
        self.min_confidence_threshold = 0.9  # 90% confidence required
        
        # Multi-source flash loan limits
        self.min_flash_loan_sources = 1
        self.max_flash_loan_sources = 6
        self.max_pool_utilization = 0.1  # Max 10% of pool liquidity
        
        # Trading behavior
        self.trades_per_day_limit = 10  # Conservative - fewer trades
        self.abort_on_uncertainty = True  # Always abort if uncertain
        
        # Profit vault - all profits returned here (from environment)
        self.profit_vault = os.environ.get("PROFIT_VAULT_ADDRESS", "0x73B3b1dE0F489c5279e555121d2b84B0d3C9D801")

        logger.info("═══════════════════════════════════════════════════════════════")
        logger.info("  PRIME DIRECTIVE ACTIVATED: Deterministic Flash-Loan Solver")
        logger.info("  Mode: Zero-capital arbitrage | Private broadcast only")
        logger.info("  Constraints: 1-6 sources | 0.5% min profit | 0.5% max slippage")
        logger.info("═══════════════════════════════════════════════════════════════")
    
    def get_prime_directive(self) -> Dict:
        """Return the active prime directive and all constraints"""
        return {
            "prime_directive": self.PRIME_DIRECTIVE,
            "agent_persona": self.AGENT_PERSONA,
            "deterministic_constraints": self.DETERMINISTIC_CONSTRAINTS,
            "trading_behavior": self.TRADING_BEHAVIOR,
            "thresholds": {
                "max_trade_amount": self.max_trade_amount,
                "min_profit_threshold_percent": self.min_profit_threshold,
                "max_slippage_percent": self.max_slippage,
                "max_gas_ratio": self.max_gas_ratio,
                "min_confidence_threshold": self.min_confidence_threshold,
                "min_flash_loan_sources": self.min_flash_loan_sources,
                "max_flash_loan_sources": self.max_flash_loan_sources,
                "max_pool_utilization": self.max_pool_utilization,
                "trades_per_day_limit": self.trades_per_day_limit
            },
            "profit_vault": self.profit_vault,
            "status": "ACTIVE",
            "mode": "deterministic_flash_loan_solver"
        }

    def _build_validation_prompt(self, trade: TradeRequest) -> str:
        """Build deterministic validation prompt"""
        constraints_str = "\n".join(f"  {i+1}. {c}" for i, c in enumerate(self.DETERMINISTIC_CONSTRAINTS))
        
        return f"""{self.AGENT_PERSONA}

DETERMINISTIC CONSTRAINTS (ALL MUST BE SATISFIED):
{constraints_str}

TRADE REQUEST FOR DETERMINISTIC VALIDATION:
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

DETERMINISTIC VALIDATION CHECKLIST:
1. MATHEMATICAL PROOF: Does profit > gas_cost + slippage_buffer? (Show calculation)
2. ORDERING CONSTRAINT: Is this trade properly ordered in a deterministic batch?
3. ATOMICITY: Can this trade fail partially? (Must be all-or-nothing)
4. MEV RESISTANCE: Is execution order deterministic and front-run resistant?
5. REPRODUCIBILITY: Would re-execution produce identical results?

Provide your DETERMINISTIC VALIDATION in JSON format:
{{
    "decision": "approved" | "rejected" | "requires_review",
    "risk_level": "low" | "medium" | "high" | "critical",
    "confidence_score": 0.0-1.0,
    "profit_estimate_percent": number,
    "mathematical_proof": "explicit calculation showing profit > costs",
    "constraints_satisfied": ["list of satisfied constraints"],
    "constraints_violated": ["list of violated constraints"],
    "determinism_score": 0.0-1.0,
    "risk_factors": ["list", "of", "risk", "factors"],
    "recommendations": ["list", "of", "recommendations"],
    "explanation": "detailed deterministic reasoning"
}}

CRITICAL: Only approve if ALL deterministic constraints are satisfied with mathematical certainty.
Respond ONLY with the JSON object."""

    def _parse_ai_response(self, response_text: str, trade_id: str) -> ValidationResult:
        """Parse the AI response into a ValidationResult with deterministic proof data"""
        try:
            # Clean the response (remove markdown code blocks if present)
            clean_response = response_text.strip()
            if clean_response.startswith("```"):
                clean_response = clean_response.split("```")[1]
                if clean_response.startswith("json"):
                    clean_response = clean_response[4:]
            clean_response = clean_response.strip()

            data = json.loads(clean_response)
            
            # Extract deterministic proof data
            constraints_satisfied = data.get("constraints_satisfied", [])
            constraints_violated = data.get("constraints_violated", [])
            determinism_score = float(data.get("determinism_score", 0.0))
            mathematical_proof = data.get("mathematical_proof", "")
            confidence_score = float(data.get("confidence_score", 0.5))
            decision = data.get("decision", "requires_review")
            
            # ENFORCE: Override decision if deterministic constraints violated
            if constraints_violated:
                decision = "rejected"
                logger.warning(f"Trade {trade_id} rejected due to violated constraints: {constraints_violated}")
            
            # ENFORCE: Reject if confidence below threshold
            if confidence_score < self.min_confidence_threshold and decision == "approved":
                decision = "requires_review"
                logger.warning(f"Trade {trade_id} requires review: confidence {confidence_score} < threshold {self.min_confidence_threshold}")
            
            # ENFORCE: Reject if determinism score too low
            if determinism_score < 0.8 and decision == "approved":
                decision = "rejected"
                logger.warning(f"Trade {trade_id} rejected: determinism score {determinism_score} < 0.8")

            return ValidationResult(
                trade_id=trade_id,
                decision=TradeDecision(decision),
                risk_level=RiskLevel(data.get("risk_level", "medium")),
                confidence_score=confidence_score,
                profit_estimate=float(data.get("profit_estimate_percent", 0.0)),
                risk_factors=data.get("risk_factors", []),
                recommendations=data.get("recommendations", []),
                explanation=data.get("explanation", "No explanation provided"),
                validated_at=datetime.utcnow().isoformat(),
                ai_model=self.model,
                mathematical_proof=mathematical_proof,
                constraints_satisfied=constraints_satisfied,
                constraints_violated=constraints_violated,
                determinism_score=determinism_score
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
                ai_model=self.model,
                mathematical_proof="",
                constraints_satisfied=[],
                constraints_violated=["Response parsing failed - unable to verify constraints"],
                determinism_score=0.0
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
                ai_model="pre-validation",
                mathematical_proof="Pre-validation check failed",
                constraints_satisfied=[],
                constraints_violated=pre_check_issues,
                determinism_score=0.0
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

    def generate_deterministic_strategy(
        self,
        token_pair: str,
        amount: float,
        chain: str,
        flash_loan_providers: List[str] = None
    ) -> Dict:
        """
        Generate a deterministic multi-flashloan strategy
        
        RESTRICTED TO DETERMINISTIC APPROACHES ONLY:
        - No probabilistic strategies
        - No market speculation
        - Only mathematically provable arbitrage
        
        Args:
            token_pair: Token pair (e.g., "ETH/USDC")
            amount: Trade amount
            chain: Blockchain network
            flash_loan_providers: List of flash loan providers to consider
            
        Returns:
            Dict with deterministic strategy
        """
        providers = flash_loan_providers or ["Aave", "dYdX", "Balancer"]
        
        prompt = f"""{self.AGENT_PERSONA}

Generate a DETERMINISTIC multi-flashloan arbitrage strategy for:
- Token Pair: {token_pair}
- Amount: {amount}
- Chain: {chain}
- Available Flash Loan Providers: {', '.join(providers)}

STRATEGY CONSTRAINTS (MANDATORY):
1. Must be DETERMINISTIC - no randomness, no speculation
2. Must use ATOMIC execution - all-or-nothing
3. Must be MEV-RESISTANT through deterministic ordering
4. Must have MATHEMATICAL PROOF of profitability
5. Must specify exact EXECUTION ORDER

ALLOWED STRATEGIES (Choose one):
- DETERMINISTIC_ARBITRAGE: Exploit price differences with guaranteed profit
- WRAPPED_MULTI_FLASHLOAN: Batch multiple flash loans with deterministic ordering
- ATOMIC_SWAP_ARBITRAGE: Single-transaction atomic arbitrage

NOT ALLOWED:
- Market making (non-deterministic)
- Momentum trading (speculative)
- Mean reversion (probabilistic)
- Any strategy requiring price prediction

Provide your DETERMINISTIC STRATEGY in JSON format:
{{
    "token_pair": "{token_pair}",
    "strategy_type": "DETERMINISTIC_ARBITRAGE" | "WRAPPED_MULTI_FLASHLOAN" | "ATOMIC_SWAP_ARBITRAGE",
    "execution_order": [
        {{"step": 1, "action": "description", "protocol": "name"}},
        {{"step": 2, "action": "description", "protocol": "name"}}
    ],
    "flash_loan_sequence": [
        {{"provider": "name", "token": "address", "amount": number}}
    ],
    "deterministic_ordering": {{
        "sort_key": "token_address_ascending",
        "tiebreaker": "amount_ascending"
    }},
    "mathematical_proof": {{
        "input_value": number,
        "expected_output": number,
        "gas_cost": number,
        "net_profit": number,
        "profit_formula": "explicit formula"
    }},
    "atomicity_guarantee": "explanation of atomic execution",
    "mev_resistance": "explanation of MEV resistance",
    "execution_hash_method": "SHA256 of ordered inputs",
    "risk_parameters": {{
        "max_slippage_percent": number,
        "deadline_seconds": number,
        "revert_on_loss": true
    }},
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

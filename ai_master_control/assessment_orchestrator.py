"""
Assessment Orchestrator
Unified decision-making engine for trade assessment and approval.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum
import statistics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AssessmentDecision(Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING_REVIEW = "pending_review"


@dataclass
class TradeAssessment:
    trade_hash: str
    profit_score: float
    risk_score: float
    security_score: float
    anonymity_score: float
    composite_score: float
    decision: AssessmentDecision
    rejection_reason: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AssessmentWeights:
    profit_weight: float = 0.30
    risk_weight: float = 0.25
    security_weight: float = 0.30
    anonymity_weight: float = 0.15
    
    def normalize(self):
        """Ensure weights sum to 1.0."""
        total = self.profit_weight + self.risk_weight + self.security_weight + self.anonymity_weight
        if total > 0:
            self.profit_weight /= total
            self.risk_weight /= total
            self.security_weight /= total
            self.anonymity_weight /= total


class AssessmentOrchestrator:
    """Orchestrates multi-dimensional trade assessments."""
    
    def __init__(self):
        self.weights = AssessmentWeights()
        self.assessment_history: List[TradeAssessment] = []
        self.performance_metrics = {
            "profit_accuracy": 0.0,
            "risk_prediction_accuracy": 0.0,
            "security_incident_rate": 0.0,
            "anonymity_breach_rate": 0.0
        }
        self.approval_thresholds = {
            "profit_score": 50,
            "risk_score": 50,
            "security_score": 70,
            "anonymity_score": 50,
            "composite_score": 60
        }
        self.status = "initialized"
    
    async def initialize(self):
        """Initialize the orchestrator."""
        logger.info("Initializing Assessment Orchestrator...")
        self.status = "active"
        return True
    
    async def assess_trade_opportunity(
        self,
        token: str,
        amount: float,
        trade_data: Dict[str, Any]
    ) -> TradeAssessment:
        """Perform comprehensive trade assessment."""
        
        # Calculate individual scores
        profit_score = await self._calculate_profit_score(token, amount, trade_data)
        risk_score = await self._calculate_risk_score(token, amount, trade_data)
        security_score = await self._calculate_security_score(trade_data)
        anonymity_score = await self._calculate_anonymity_score(trade_data)
        
        # Calculate composite score
        composite_score = (
            profit_score * self.weights.profit_weight +
            risk_score * self.weights.risk_weight +
            security_score * self.weights.security_weight +
            anonymity_score * self.weights.anonymity_weight
        )
        
        # Make decision
        decision, rejection_reason = self._make_decision(
            profit_score, risk_score, security_score, anonymity_score, composite_score
        )
        
        # Create assessment
        trade_hash = self._hash_trade(token, amount, trade_data)
        assessment = TradeAssessment(
            trade_hash=trade_hash,
            profit_score=profit_score,
            risk_score=risk_score,
            security_score=security_score,
            anonymity_score=anonymity_score,
            composite_score=composite_score,
            decision=decision,
            rejection_reason=rejection_reason
        )
        
        # Record assessment
        self.assessment_history.append(assessment)
        
        logger.info(f"Assessment complete: {trade_hash}")
        logger.info(f"Scores: P={profit_score:.1f}, R={risk_score:.1f}, S={security_score:.1f}, A={anonymity_score:.1f}")
        logger.info(f"Composite: {composite_score:.1f}, Decision: {decision.value}")
        
        return assessment
    
    async def _calculate_profit_score(
        self, 
        token: str, 
        amount: float, 
        trade_data: Dict[str, Any]
    ) -> float:
        """Calculate profit potential score."""
        score = 70.0
        
        # Analyze trade size
        if amount < 1.0:
            score += 10
        elif amount > 100.0:
            score -= 15
        
        # Analyze historical similar trades
        similar_trades = self._find_similar_trades(token, trade_data)
        if similar_trades:
            success_rate = sum(1 for t in similar_trades if t.decision == AssessmentDecision.APPROVED) / len(similar_trades)
            score = score * 0.7 + (success_rate * 100) * 0.3
        
        return min(100.0, max(0.0, score))
    
    async def _calculate_risk_score(
        self, 
        token: str, 
        amount: float, 
        trade_data: Dict[str, Any]
    ) -> float:
        """Calculate risk assessment score."""
        score = 75.0
        
        # Penalize large amounts
        if amount > 100.0:
            score -= 20
        
        # Analyze volatility
        volatility = trade_data.get("volatility", 0.5)
        score -= volatility * 20
        
        return min(100.0, max(0.0, score))
    
    async def _calculate_security_score(self, trade_data: Dict[str, Any]) -> float:
        """Calculate security assessment score."""
        score = 85.0
        
        # Check payload size
        payload_size = len(str(trade_data).encode())
        if payload_size > 10000:
            score -= 15
        
        # Check for security features
        if trade_data.get("uses_mev_protection"):
            score += 10
        if trade_data.get("uses_reentrancy_guard"):
            score += 10
        if trade_data.get("has_audit"):
            score += 15
        
        return min(100.0, max(0.0, score))
    
    async def _calculate_anonymity_score(self, trade_data: Dict[str, Any]) -> float:
        """Calculate anonymity/privacy score."""
        score = 65.0
        
        # Check privacy features
        if trade_data.get("uses_zk_proofs"):
            score += 20
        if trade_data.get("uses_mixer"):
            score += 15
        if trade_data.get("uses_stealth_address"):
            score += 10
        
        return min(100.0, max(0.0, score))
    
    def _make_decision(
        self,
        profit_score: float,
        risk_score: float,
        security_score: float,
        anonymity_score: float,
        composite_score: float
    ) -> tuple[AssessmentDecision, Optional[str]]:
        """Make trade approval decision based on scores."""
        
        # Check individual thresholds
        if profit_score < self.approval_thresholds["profit_score"]:
            return AssessmentDecision.REJECTED, "Insufficient profit potential"
        
        if risk_score < self.approval_thresholds["risk_score"]:
            return AssessmentDecision.REJECTED, "Risk too high"
        
        if security_score < self.approval_thresholds["security_score"]:
            return AssessmentDecision.REJECTED, "Security concerns"
        
        if anonymity_score < self.approval_thresholds["anonymity_score"]:
            return AssessmentDecision.REJECTED, "Insufficient anonymity"
        
        # Check composite threshold
        if composite_score < self.approval_thresholds["composite_score"]:
            return AssessmentDecision.REJECTED, "Composite score below threshold"
        
        return AssessmentDecision.APPROVED, None
    
    def _find_similar_trades(self, token: str, trade_data: Dict[str, Any]) -> List[TradeAssessment]:
        """Find similar historical trades."""
        similar = []
        for assessment in self.assessment_history[-100:]:
            if assessment.trade_hash.startswith(token[:8]):
                similar.append(assessment)
        return similar
    
    def _hash_trade(self, token: str, amount: float, trade_data: Dict[str, Any]) -> str:
        """Generate trade hash."""
        import hashlib
        data = f"{token}:{amount}:{str(trade_data)}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    async def update_weights(
        self,
        profit_weight: float,
        risk_weight: float,
        security_weight: float,
        anonymity_weight: float
    ):
        """Update assessment weights based on performance."""
        total = profit_weight + risk_weight + security_weight + anonymity_weight
        if total > 0:
            self.weights.profit_weight = profit_weight / total
            self.weights.risk_weight = risk_weight / total
            self.weights.security_weight = security_weight / total
            self.weights.anonymity_weight = anonymity_weight / total
            
            logger.info(f"Weights updated: P={self.weights.profit_weight:.2f}, R={self.weights.risk_weight:.2f}, S={self.weights.security_weight:.2f}, A={self.weights.anonymity_weight:.2f}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status."""
        total_assessments = len(self.assessment_history)
        approved = sum(1 for a in self.assessment_history if a.decision == AssessmentDecision.APPROVED)
        
        return {
            "status": self.status,
            "total_assessments": total_assessments,
            "approved_trades": approved,
            "rejected_trades": total_assessments - approved,
            "approval_rate": (approved / total_assessments * 100) if total_assessments > 0 else 0,
            "current_weights": {
                "profit": self.weights.profit_weight,
                "risk": self.weights.risk_weight,
                "security": self.weights.security_weight,
                "anonymity": self.weights.anonymity_weight
            }
        }

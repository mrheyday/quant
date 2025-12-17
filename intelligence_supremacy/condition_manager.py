"""
Condition Manager
Manages dynamic condition adjustment based on performance metrics.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class OpportunityCondition:
    name: str
    minimum_threshold: float
    maximum_threshold: float
    confidence_required: float
    risk_tolerance: float
    active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PerformanceMetrics:
    condition_name: str
    success_rate: float
    average_profit: float
    risk_adjusted_return: float
    condition_effectiveness: float
    samples: int


class ConditionManager:
    """Manages and dynamically adjusts opportunity conditions."""
    
    def __init__(self):
        self.conditions: Dict[str, OpportunityCondition] = {}
        self.performance_metrics: Dict[str, PerformanceMetrics] = {}
        self.adjustment_history: List[Dict[str, Any]] = []
        self.status = "initialized"
    
    async def initialize(self):
        """Initialize condition manager."""
        logger.info("Initializing Condition Manager...")
        self.status = "active"
        self._setup_default_conditions()
        return True
    
    def _setup_default_conditions(self):
        """Set up default opportunity conditions."""
        default_conditions = {
            "aggressive": OpportunityCondition(
                name="aggressive",
                minimum_threshold=500,
                maximum_threshold=10000,
                confidence_required=60,
                risk_tolerance=70
            ),
            "moderate": OpportunityCondition(
                name="moderate",
                minimum_threshold=1000,
                maximum_threshold=50000,
                confidence_required=75,
                risk_tolerance=50
            ),
            "conservative": OpportunityCondition(
                name="conservative",
                minimum_threshold=2000,
                maximum_threshold=100000,
                confidence_required=85,
                risk_tolerance=30
            )
        }
        
        self.conditions.update(default_conditions)
    
    def set_condition(
        self,
        name: str,
        min_threshold: float,
        max_threshold: float,
        confidence: float,
        risk_tol: float
    ):
        """Set or update an opportunity condition."""
        self.conditions[name] = OpportunityCondition(
            name=name,
            minimum_threshold=min_threshold,
            maximum_threshold=max_threshold,
            confidence_required=confidence,
            risk_tolerance=risk_tol
        )
        
        logger.info(f"Condition '{name}' set: ${min_threshold:.0f} - ${max_threshold:.0f}")
    
    def evaluate_opportunity(
        self,
        condition_name: str,
        profit: float,
        confidence: float,
        risk: float
    ) -> bool:
        """Evaluate if opportunity meets a condition."""
        if condition_name not in self.conditions:
            return False
        
        condition = self.conditions[condition_name]
        
        return (
            profit >= condition.minimum_threshold and
            profit <= condition.maximum_threshold and
            confidence >= condition.confidence_required and
            risk <= condition.risk_tolerance and
            condition.active
        )
    
    async def update_conditions_based_on_performance(self):
        """Periodically update conditions based on performance metrics."""
        logger.info("Evaluating condition performance for adjustment...")
        
        for cond_name, metrics in self.performance_metrics.items():
            if cond_name not in self.conditions:
                continue
            
            condition = self.conditions[cond_name]
            old_min = condition.minimum_threshold
            old_max = condition.maximum_threshold
            
            # Reinforcement learning based adjustment
            if metrics.success_rate > 80:
                # Successful - increase aggression
                condition.minimum_threshold = condition.minimum_threshold * 0.9
                condition.risk_tolerance = min(100, condition.risk_tolerance * 1.1)
                logger.info(f"Condition '{cond_name}' made more aggressive (success: {metrics.success_rate:.1f}%)")
            
            elif metrics.success_rate < 60:
                # Unsuccessful - increase conservatism
                condition.minimum_threshold = condition.minimum_threshold * 1.1
                condition.risk_tolerance = max(0, condition.risk_tolerance * 0.9)
                logger.info(f"Condition '{cond_name}' made more conservative (success: {metrics.success_rate:.1f}%)")
            
            # Record adjustment
            self.adjustment_history.append({
                "condition": cond_name,
                "old_min": old_min,
                "new_min": condition.minimum_threshold,
                "old_max": old_max,
                "new_max": condition.maximum_threshold,
                "reason": f"success_rate={metrics.success_rate:.1f}%",
                "timestamp": datetime.utcnow().isoformat()
            })
    
    def record_outcome(
        self,
        condition_name: str,
        success: bool,
        profit: float,
        risk: float
    ):
        """Record outcome for condition evaluation."""
        if condition_name not in self.performance_metrics:
            self.performance_metrics[condition_name] = PerformanceMetrics(
                condition_name=condition_name,
                success_rate=0.0,
                average_profit=0.0,
                risk_adjusted_return=0.0,
                condition_effectiveness=0.0,
                samples=0
            )
        
        metrics = self.performance_metrics[condition_name]
        
        # Update metrics with running average
        n = metrics.samples + 1
        metrics.success_rate = (metrics.success_rate * metrics.samples + (100 if success else 0)) / n
        metrics.average_profit = (metrics.average_profit * metrics.samples + profit) / n
        metrics.risk_adjusted_return = metrics.average_profit / max(1, risk)
        metrics.samples = n
    
    def get_conditions(self) -> Dict[str, Dict[str, Any]]:
        """Get all conditions."""
        return {
            name: {
                "minimum": cond.minimum_threshold,
                "maximum": cond.maximum_threshold,
                "confidence_required": cond.confidence_required,
                "risk_tolerance": cond.risk_tolerance,
                "active": cond.active
            }
            for name, cond in self.conditions.items()
        }
    
    def get_performance_metrics(self) -> Dict[str, Dict[str, float]]:
        """Get performance metrics for all conditions."""
        return {
            name: {
                "success_rate": metrics.success_rate,
                "average_profit": metrics.average_profit,
                "risk_adjusted_return": metrics.risk_adjusted_return,
                "samples": metrics.samples
            }
            for name, metrics in self.performance_metrics.items()
        }
    
    def get_adjustment_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent adjustment history."""
        return self.adjustment_history[-limit:]
    
    def get_status(self) -> Dict[str, Any]:
        """Get manager status."""
        return {
            "status": self.status,
            "conditions": len(self.conditions),
            "adjustments_made": len(self.adjustment_history),
            "active_conditions": sum(1 for c in self.conditions.values() if c.active)
        }

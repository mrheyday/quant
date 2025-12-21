"""
Flash Loan ML Adapter
Machine learning models adapted for deterministic flash loan arbitrage.

IMPORTANT: ML predictions are ADVISORY ONLY - they never override
deterministic constraints. The PRIME DIRECTIVE always takes precedence.
"""

import asyncio
import logging
import numpy as np
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from collections import deque

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FlashLoanFeatures:
    """Feature set for flash loan prediction models."""
    loan_amount_usd: float
    num_sources: int
    pool_liquidity_ratio: float
    gas_price_gwei: float
    block_utilization: float
    historical_slippage: float
    volatility_24h: float
    time_since_last_trade: float
    chain_id: int
    
    def to_array(self) -> np.ndarray:
        return np.array([
            self.loan_amount_usd,
            self.num_sources,
            self.pool_liquidity_ratio,
            self.gas_price_gwei,
            self.block_utilization,
            self.historical_slippage,
            self.volatility_24h,
            self.time_since_last_trade,
            self.chain_id
        ])


@dataclass
class PredictionResult:
    """Result from ML prediction."""
    predicted_profit_pct: float
    predicted_slippage_pct: float
    predicted_gas_cost_usd: float
    confidence_score: float
    recommendation: str  # "EXECUTE", "ABORT", "REVIEW"
    advisory_only: bool = True  # ML never overrides deterministic constraints


@dataclass 
class TradeOutcome:
    """Recorded trade outcome for learning."""
    features: FlashLoanFeatures
    actual_profit_pct: float
    actual_slippage_pct: float
    actual_gas_cost_usd: float
    success: bool
    timestamp: datetime = field(default_factory=datetime.utcnow)


class GasPredictionModel:
    """Predict gas costs for flash loan transactions."""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler() if SKLEARN_AVAILABLE else None
        self.training_data: List[Tuple[np.ndarray, float]] = []
        self.is_trained = False
        
    def train(self, features: List[np.ndarray], gas_costs: List[float]):
        """Train gas prediction model."""
        if not SKLEARN_AVAILABLE or len(features) < 10:
            return False
            
        X = np.array(features)
        y = np.array(gas_costs)
        
        X_scaled = self.scaler.fit_transform(X)
        self.model = GradientBoostingRegressor(n_estimators=100, max_depth=5)
        self.model.fit(X_scaled, y)
        self.is_trained = True
        logger.info(f"Gas prediction model trained on {len(features)} samples")
        return True
    
    def predict(self, features: FlashLoanFeatures) -> float:
        """Predict gas cost for transaction."""
        if not self.is_trained or self.model is None:
            return self._heuristic_gas_estimate(features)
            
        X = features.to_array().reshape(1, -1)
        X_scaled = self.scaler.transform(X)
        return float(self.model.predict(X_scaled)[0])
    
    def _heuristic_gas_estimate(self, features: FlashLoanFeatures) -> float:
        """Fallback heuristic when model not trained."""
        base_gas = 150000  # Base gas for flash loan
        per_source_gas = 50000 * features.num_sources
        utilization_factor = 1 + (features.block_utilization * 0.5)
        return (base_gas + per_source_gas) * features.gas_price_gwei * utilization_factor / 1e9


class SlippagePredictionModel:
    """Predict slippage for flash loan trades."""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler() if SKLEARN_AVAILABLE else None
        self.is_trained = False
        
    def train(self, features: List[np.ndarray], slippages: List[float]):
        """Train slippage prediction model."""
        if not SKLEARN_AVAILABLE or len(features) < 10:
            return False
            
        X = np.array(features)
        y = np.array(slippages)
        
        X_scaled = self.scaler.fit_transform(X)
        self.model = RandomForestRegressor(n_estimators=100, max_depth=6)
        self.model.fit(X_scaled, y)
        self.is_trained = True
        logger.info(f"Slippage prediction model trained on {len(features)} samples")
        return True
    
    def predict(self, features: FlashLoanFeatures) -> float:
        """Predict slippage percentage."""
        if not self.is_trained or self.model is None:
            return self._heuristic_slippage(features)
            
        X = features.to_array().reshape(1, -1)
        X_scaled = self.scaler.transform(X)
        return float(self.model.predict(X_scaled)[0])
    
    def _heuristic_slippage(self, features: FlashLoanFeatures) -> float:
        """Fallback heuristic slippage estimate."""
        base_slippage = 0.1  # 0.1% base
        size_impact = (features.loan_amount_usd / 1_000_000) * 0.05
        liquidity_impact = (1 - features.pool_liquidity_ratio) * 0.2
        volatility_impact = features.volatility_24h * 0.1
        source_reduction = 0.15 * (features.num_sources - 1)  # Multi-source reduces slippage
        
        return max(0.01, base_slippage + size_impact + liquidity_impact + volatility_impact - source_reduction)


class ProfitabilityPredictor:
    """Predict if a flash loan opportunity will be profitable."""
    
    def __init__(self):
        self.gas_model = GasPredictionModel()
        self.slippage_model = SlippagePredictionModel()
        self.outcome_history: deque = deque(maxlen=1000)
        self.success_threshold = 0.9  # 90% confidence required
        
    async def initialize(self):
        """Initialize the predictor."""
        logger.info("Initializing Flash Loan ML Adapter...")
        return True
    
    def record_outcome(self, outcome: TradeOutcome):
        """Record trade outcome for continuous learning."""
        self.outcome_history.append(outcome)
        
        if len(self.outcome_history) >= 50 and len(self.outcome_history) % 25 == 0:
            self._retrain_models()
    
    def _retrain_models(self):
        """Retrain models with latest outcomes."""
        features = [o.features.to_array() for o in self.outcome_history]
        gas_costs = [o.actual_gas_cost_usd for o in self.outcome_history]
        slippages = [o.actual_slippage_pct for o in self.outcome_history]
        
        self.gas_model.train(features, gas_costs)
        self.slippage_model.train(features, slippages)
        
        logger.info(f"Models retrained with {len(self.outcome_history)} outcomes")
    
    def predict(self, features: FlashLoanFeatures, expected_profit_pct: float) -> PredictionResult:
        """
        Predict profitability of a flash loan opportunity.
        
        IMPORTANT: This is ADVISORY ONLY. Deterministic constraints
        from the PRIME DIRECTIVE always take precedence.
        """
        predicted_gas = self.gas_model.predict(features)
        predicted_slippage = self.slippage_model.predict(features)
        
        net_profit_pct = expected_profit_pct - predicted_slippage - (predicted_gas / features.loan_amount_usd * 100)
        
        success_rate = self._calculate_success_rate(features)
        confidence = min(0.99, success_rate * (1 - predicted_slippage / 10))
        
        if net_profit_pct < 0.5:  # Below min profit threshold
            recommendation = "ABORT"
        elif confidence < self.success_threshold:
            recommendation = "REVIEW"
        else:
            recommendation = "EXECUTE"
        
        return PredictionResult(
            predicted_profit_pct=net_profit_pct,
            predicted_slippage_pct=predicted_slippage,
            predicted_gas_cost_usd=predicted_gas,
            confidence_score=confidence,
            recommendation=recommendation,
            advisory_only=True
        )
    
    def _calculate_success_rate(self, features: FlashLoanFeatures) -> float:
        """Calculate historical success rate for similar trades."""
        if len(self.outcome_history) < 10:
            return 0.5  # Default to 50% when no history
        
        similar_trades = [
            o for o in self.outcome_history
            if abs(o.features.loan_amount_usd - features.loan_amount_usd) < features.loan_amount_usd * 0.5
            and o.features.chain_id == features.chain_id
        ]
        
        if len(similar_trades) < 5:
            return 0.5
        
        successes = sum(1 for o in similar_trades if o.success)
        return successes / len(similar_trades)
    
    def get_optimization_suggestions(self, features: FlashLoanFeatures) -> Dict[str, Any]:
        """Get ML-based suggestions to optimize trade."""
        suggestions = []
        
        if features.num_sources == 1 and features.loan_amount_usd > 50000:
            suggestions.append({
                "type": "split_sources",
                "reason": "Large loan amount - split into multiple sources to reduce slippage",
                "recommended_sources": min(6, max(2, int(features.loan_amount_usd / 25000)))
            })
        
        if features.pool_liquidity_ratio < 0.3:
            suggestions.append({
                "type": "reduce_size",
                "reason": "Low pool liquidity - reduce loan size",
                "recommended_reduction_pct": 30
            })
        
        if features.gas_price_gwei > 50:
            suggestions.append({
                "type": "wait_for_gas",
                "reason": "High gas prices - wait for lower gas",
                "target_gas_gwei": 30
            })
        
        if features.volatility_24h > 5:
            suggestions.append({
                "type": "increase_margin",
                "reason": "High volatility - require higher profit margin",
                "recommended_margin_pct": 1.0
            })
        
        return {
            "suggestions": suggestions,
            "predicted_slippage": self.slippage_model.predict(features),
            "predicted_gas": self.gas_model.predict(features),
            "advisory_only": True
        }


class FlashLoanMLAdapter:
    """
    Main adapter integrating ML with deterministic flash loan system.
    
    IMPORTANT: ML predictions are ADVISORY ONLY.
    The PRIME DIRECTIVE and deterministic constraints always take precedence.
    """
    
    MIN_PROFIT_MARGIN_BPS = 50  # 0.5% - from PRIME DIRECTIVE
    MAX_SLIPPAGE_PCT = 0.5  # From deterministic constraints
    MIN_CONFIDENCE = 0.9  # 90% confidence required
    
    def __init__(self):
        self.predictor = ProfitabilityPredictor()
        self.trade_count = 0
        self.successful_predictions = 0
        self.status = "initialized"
        
    async def initialize(self):
        """Initialize the ML adapter."""
        await self.predictor.initialize()
        self.status = "active"
        logger.info("FlashLoanMLAdapter initialized - ADVISORY MODE")
        return True
    
    def evaluate_opportunity(
        self,
        loan_amount_usd: float,
        num_sources: int,
        pool_liquidity_ratio: float,
        gas_price_gwei: float,
        expected_profit_pct: float,
        chain_id: int = 1,
        volatility_24h: float = 2.0,
        block_utilization: float = 0.5
    ) -> Dict[str, Any]:
        """
        Evaluate a flash loan opportunity using ML.
        
        Returns advisory recommendation - deterministic constraints
        from DeterministicFlashLoanOrchestrator always override.
        """
        features = FlashLoanFeatures(
            loan_amount_usd=loan_amount_usd,
            num_sources=num_sources,
            pool_liquidity_ratio=pool_liquidity_ratio,
            gas_price_gwei=gas_price_gwei,
            block_utilization=block_utilization,
            historical_slippage=0.2,
            volatility_24h=volatility_24h,
            time_since_last_trade=60,
            chain_id=chain_id
        )
        
        prediction = self.predictor.predict(features, expected_profit_pct)
        suggestions = self.predictor.get_optimization_suggestions(features)
        
        deterministic_override = self._check_deterministic_constraints(
            prediction, expected_profit_pct
        )
        
        return {
            "ml_prediction": {
                "predicted_profit_pct": prediction.predicted_profit_pct,
                "predicted_slippage_pct": prediction.predicted_slippage_pct,
                "predicted_gas_cost_usd": prediction.predicted_gas_cost_usd,
                "confidence_score": prediction.confidence_score,
                "recommendation": prediction.recommendation
            },
            "optimization_suggestions": suggestions["suggestions"],
            "deterministic_override": deterministic_override,
            "final_recommendation": deterministic_override.get("recommendation") or prediction.recommendation,
            "advisory_only": True,
            "prime_directive_enforced": True
        }
    
    def _check_deterministic_constraints(
        self,
        prediction: PredictionResult,
        expected_profit_pct: float
    ) -> Dict[str, Any]:
        """Check if deterministic constraints override ML recommendation."""
        overrides = []
        final_recommendation = None
        
        if expected_profit_pct < (self.MIN_PROFIT_MARGIN_BPS / 100):
            overrides.append({
                "constraint": "MIN_PROFIT_MARGIN",
                "reason": f"Profit {expected_profit_pct}% below minimum {self.MIN_PROFIT_MARGIN_BPS/100}%",
                "action": "ABORT"
            })
            final_recommendation = "ABORT"
        
        if prediction.predicted_slippage_pct > self.MAX_SLIPPAGE_PCT:
            overrides.append({
                "constraint": "MAX_SLIPPAGE",
                "reason": f"Predicted slippage {prediction.predicted_slippage_pct}% exceeds max {self.MAX_SLIPPAGE_PCT}%",
                "action": "ABORT"
            })
            final_recommendation = "ABORT"
        
        if prediction.confidence_score < self.MIN_CONFIDENCE:
            overrides.append({
                "constraint": "MIN_CONFIDENCE",
                "reason": f"Confidence {prediction.confidence_score:.2%} below threshold {self.MIN_CONFIDENCE:.2%}",
                "action": "ABORT"
            })
            final_recommendation = "ABORT"
        
        return {
            "overrides": overrides,
            "recommendation": final_recommendation,
            "deterministic_enforced": len(overrides) > 0
        }
    
    def record_trade_outcome(
        self,
        features: FlashLoanFeatures,
        actual_profit_pct: float,
        actual_slippage_pct: float,
        actual_gas_cost_usd: float,
        success: bool
    ):
        """Record trade outcome for continuous learning."""
        outcome = TradeOutcome(
            features=features,
            actual_profit_pct=actual_profit_pct,
            actual_slippage_pct=actual_slippage_pct,
            actual_gas_cost_usd=actual_gas_cost_usd,
            success=success
        )
        
        self.predictor.record_outcome(outcome)
        self.trade_count += 1
        
        if success:
            self.successful_predictions += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Get ML adapter statistics."""
        return {
            "status": self.status,
            "trade_count": self.trade_count,
            "successful_predictions": self.successful_predictions,
            "success_rate": self.successful_predictions / max(1, self.trade_count),
            "outcomes_recorded": len(self.predictor.outcome_history),
            "gas_model_trained": self.predictor.gas_model.is_trained,
            "slippage_model_trained": self.predictor.slippage_model.is_trained,
            "advisory_mode": True,
            "prime_directive_enforced": True
        }


_ml_adapter: Optional[FlashLoanMLAdapter] = None

def get_ml_adapter() -> FlashLoanMLAdapter:
    """Get or create the ML adapter singleton."""
    global _ml_adapter
    if _ml_adapter is None:
        _ml_adapter = FlashLoanMLAdapter()
    return _ml_adapter

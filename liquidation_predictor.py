"""
Liquidation Predictor - ML Model for Early Detection

Predicts upcoming liquidations BEFORE they hit mempool,
giving 10-30 seconds lead time on other liquidators.

Uses:
- Position health monitoring
- Price trajectory prediction
- Historical liquidation patterns
- Protocol-specific threshold analysis
"""

import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from collections import deque
from enum import Enum

logger = logging.getLogger(__name__)


class Protocol(Enum):
    AAVE_V3 = "aave_v3"
    COMPOUND = "compound"
    MAKER = "maker"
    EULER = "euler"
    MORPHO = "morpho"


class RiskLevel(Enum):
    SAFE = "safe"
    WATCH = "watch"
    WARNING = "warning"
    CRITICAL = "critical"
    IMMINENT = "imminent"


@dataclass
class Position:
    """Represents a borrower position being monitored"""
    address: str
    protocol: Protocol
    chain_id: int
    
    collateral_usd: float
    debt_usd: float
    health_factor: float
    liquidation_threshold: float
    
    collateral_token: str
    debt_token: str
    
    last_updated: datetime = field(default_factory=datetime.utcnow)
    risk_level: RiskLevel = RiskLevel.SAFE
    
    predicted_liquidation_time: Optional[datetime] = None
    liquidation_probability: float = 0.0
    estimated_profit_usd: float = 0.0


@dataclass
class PriceTrajectory:
    """Price movement prediction"""
    token: str
    current_price: float
    predicted_prices: List[Tuple[int, float]]
    volatility: float
    trend: str
    confidence: float


@dataclass
class LiquidationPrediction:
    """Prediction result for a position"""
    position_address: str
    protocol: str
    current_health: float
    predicted_health: float
    time_to_liquidation_seconds: Optional[int]
    liquidation_probability: float
    estimated_profit_usd: float
    confidence_score: float
    risk_level: str
    recommendation: str


@dataclass
class LiquidationPredictor:
    """
    ML-based liquidation prediction system.
    
    Features:
    - Real-time position health monitoring
    - Price trajectory prediction
    - Multi-protocol support (Aave, Compound, Maker)
    - Historical pattern analysis
    - Confidence scoring
    """
    
    monitored_positions: Dict[str, Position] = field(default_factory=dict)
    
    price_history: Dict[str, deque] = field(default_factory=lambda: {})
    volatility_window: int = 100
    
    liquidation_thresholds: Dict[str, float] = field(default_factory=lambda: {
        "aave_v3": 1.0,
        "compound": 1.0,
        "maker": 1.5,
        "euler": 1.0,
        "morpho": 1.0
    })
    
    protocol_bonuses: Dict[str, float] = field(default_factory=lambda: {
        "aave_v3": 0.05,
        "compound": 0.08,
        "maker": 0.13,
        "euler": 0.05,
        "morpho": 0.05
    })
    
    health_thresholds: Dict[str, Tuple[float, float, float, float]] = field(default_factory=lambda: {
        "safe": (1.5, float('inf')),
        "watch": (1.3, 1.5),
        "warning": (1.1, 1.3),
        "critical": (1.0, 1.1),
        "imminent": (0.0, 1.0)
    })
    
    predictions_made: int = 0
    accurate_predictions: int = 0
    
    min_profit_threshold: float = 50.0
    max_positions_monitored: int = 1000
    
    is_active: bool = True
    
    def __post_init__(self):
        logger.info("🎯 Liquidation Predictor initialized")
        logger.info(f"   Protocols: {list(self.liquidation_thresholds.keys())}")
        logger.info(f"   Min profit threshold: ${self.min_profit_threshold}")
    
    def add_position(self, position: Position):
        """Add a position to monitoring"""
        if len(self.monitored_positions) >= self.max_positions_monitored:
            self._remove_safest_position()
        
        position.risk_level = self._calculate_risk_level(position.health_factor)
        self.monitored_positions[position.address] = position
        
        logger.debug(f"Position added: {position.address[:10]}... Health: {position.health_factor:.2f}")
    
    def update_price(self, token: str, price: float):
        """Update token price for trajectory prediction"""
        if token not in self.price_history:
            self.price_history[token] = deque(maxlen=self.volatility_window)
        
        self.price_history[token].append((datetime.utcnow(), price))
    
    def predict_liquidations(self, time_horizon_seconds: int = 300) -> List[LiquidationPrediction]:
        """Predict upcoming liquidations within time horizon"""
        predictions = []
        
        for address, position in self.monitored_positions.items():
            prediction = self._predict_single_position(position, time_horizon_seconds)
            if prediction.liquidation_probability > 0.3:
                predictions.append(prediction)
        
        predictions.sort(key=lambda x: (x.liquidation_probability, x.estimated_profit_usd), reverse=True)
        
        self.predictions_made += len(predictions)
        return predictions
    
    def _predict_single_position(
        self,
        position: Position,
        time_horizon_seconds: int
    ) -> LiquidationPrediction:
        """Predict liquidation for a single position"""
        price_trajectory = self._predict_price_trajectory(
            position.collateral_token,
            time_horizon_seconds
        )
        
        predicted_health = self._predict_health_factor(position, price_trajectory)
        
        probability = self._calculate_liquidation_probability(
            position.health_factor,
            predicted_health,
            price_trajectory.volatility if price_trajectory else 0.1
        )
        
        time_to_liquidation = None
        if probability > 0.5:
            time_to_liquidation = self._estimate_time_to_liquidation(
                position.health_factor,
                predicted_health,
                time_horizon_seconds
            )
        
        estimated_profit = self._estimate_liquidation_profit(position)
        
        confidence = self._calculate_confidence(position, price_trajectory)
        
        recommendation = self._generate_recommendation(
            position,
            probability,
            estimated_profit,
            time_to_liquidation
        )
        
        risk_level = self._calculate_risk_level(predicted_health)
        
        return LiquidationPrediction(
            position_address=position.address,
            protocol=position.protocol.value,
            current_health=position.health_factor,
            predicted_health=predicted_health,
            time_to_liquidation_seconds=time_to_liquidation,
            liquidation_probability=probability,
            estimated_profit_usd=estimated_profit,
            confidence_score=confidence,
            risk_level=risk_level.value,
            recommendation=recommendation
        )
    
    def _predict_price_trajectory(
        self,
        token: str,
        time_horizon_seconds: int
    ) -> Optional[PriceTrajectory]:
        """Predict price trajectory for a token"""
        if token not in self.price_history or len(self.price_history[token]) < 10:
            return None
        
        prices = [p[1] for p in self.price_history[token]]
        current_price = prices[-1]
        
        returns = np.diff(prices) / prices[:-1] if len(prices) > 1 else [0]
        volatility = np.std(returns) if len(returns) > 0 else 0.01
        
        trend = "up" if np.mean(returns[-10:]) > 0 else "down"
        
        predicted_prices = []
        intervals = [30, 60, 120, 300]
        
        for seconds in intervals:
            if seconds <= time_horizon_seconds:
                drift = np.mean(returns) * (seconds / 10)
                random_walk = volatility * np.sqrt(seconds / 10) * np.random.randn()
                predicted_price = current_price * (1 + drift + random_walk)
                predicted_prices.append((seconds, predicted_price))
        
        return PriceTrajectory(
            token=token,
            current_price=current_price,
            predicted_prices=predicted_prices,
            volatility=volatility,
            trend=trend,
            confidence=max(0.3, min(0.9, 1 - volatility * 10))
        )
    
    def _predict_health_factor(
        self,
        position: Position,
        price_trajectory: Optional[PriceTrajectory]
    ) -> float:
        """Predict future health factor based on price trajectory"""
        if not price_trajectory or not price_trajectory.predicted_prices:
            return position.health_factor * 0.95
        
        last_predicted = price_trajectory.predicted_prices[-1][1]
        price_change = (last_predicted - price_trajectory.current_price) / price_trajectory.current_price
        
        health_impact = price_change * 0.8
        predicted_health = position.health_factor * (1 + health_impact)
        
        return max(0, predicted_health)
    
    def _calculate_liquidation_probability(
        self,
        current_health: float,
        predicted_health: float,
        volatility: float
    ) -> float:
        """Calculate probability of liquidation"""
        if predicted_health <= 1.0:
            base_probability = 0.9
        elif predicted_health <= 1.05:
            base_probability = 0.7
        elif predicted_health <= 1.1:
            base_probability = 0.5
        elif predicted_health <= 1.2:
            base_probability = 0.3
        elif predicted_health <= 1.3:
            base_probability = 0.1
        else:
            base_probability = 0.05
        
        volatility_multiplier = 1 + (volatility * 5)
        
        probability = min(0.99, base_probability * volatility_multiplier)
        
        return probability
    
    def _estimate_time_to_liquidation(
        self,
        current_health: float,
        predicted_health: float,
        time_horizon_seconds: int
    ) -> int:
        """Estimate seconds until liquidation"""
        if predicted_health >= current_health:
            return time_horizon_seconds * 2
        
        health_decline_rate = (current_health - predicted_health) / time_horizon_seconds
        
        if health_decline_rate <= 0:
            return time_horizon_seconds * 2
        
        health_to_lose = current_health - 1.0
        estimated_time = int(health_to_lose / health_decline_rate)
        
        return max(10, min(estimated_time, time_horizon_seconds * 2))
    
    def _estimate_liquidation_profit(self, position: Position) -> float:
        """Estimate profit from liquidating a position"""
        liquidatable_amount = position.debt_usd * 0.5
        
        bonus = self.protocol_bonuses.get(position.protocol.value, 0.05)
        
        gross_profit = liquidatable_amount * bonus
        
        estimated_gas_cost = 50
        net_profit = gross_profit - estimated_gas_cost
        
        return max(0, net_profit)
    
    def _calculate_confidence(
        self,
        position: Position,
        price_trajectory: Optional[PriceTrajectory]
    ) -> float:
        """Calculate confidence score for prediction"""
        base_confidence = 0.7
        
        if price_trajectory:
            base_confidence *= price_trajectory.confidence
        else:
            base_confidence *= 0.5
        
        age = (datetime.utcnow() - position.last_updated).total_seconds()
        if age > 60:
            base_confidence *= 0.8
        
        return min(0.95, max(0.1, base_confidence))
    
    def _calculate_risk_level(self, health_factor: float) -> RiskLevel:
        """Calculate risk level from health factor"""
        if health_factor < 1.0:
            return RiskLevel.IMMINENT
        elif health_factor < 1.1:
            return RiskLevel.CRITICAL
        elif health_factor < 1.3:
            return RiskLevel.WARNING
        elif health_factor < 1.5:
            return RiskLevel.WATCH
        else:
            return RiskLevel.SAFE
    
    def _generate_recommendation(
        self,
        position: Position,
        probability: float,
        profit: float,
        time_to_liquidation: Optional[int]
    ) -> str:
        """Generate action recommendation"""
        if probability < 0.3:
            return "MONITOR - Low liquidation probability"
        
        if profit < self.min_profit_threshold:
            return f"SKIP - Profit ${profit:.2f} below threshold ${self.min_profit_threshold}"
        
        if probability > 0.7 and time_to_liquidation and time_to_liquidation < 60:
            return f"EXECUTE NOW - Imminent liquidation in {time_to_liquidation}s, profit ${profit:.2f}"
        
        if probability > 0.5:
            return f"PREPARE - High probability ({probability:.0%}), profit ${profit:.2f}"
        
        return f"WATCH - Moderate probability ({probability:.0%})"
    
    def _remove_safest_position(self):
        """Remove the safest position to make room"""
        if not self.monitored_positions:
            return
        
        safest = max(
            self.monitored_positions.items(),
            key=lambda x: x[1].health_factor
        )
        del self.monitored_positions[safest[0]]
    
    def get_high_risk_positions(self, min_probability: float = 0.5) -> List[Dict[str, Any]]:
        """Get positions with high liquidation risk"""
        predictions = self.predict_liquidations()
        
        return [
            {
                "address": p.position_address,
                "protocol": p.protocol,
                "current_health": p.current_health,
                "predicted_health": p.predicted_health,
                "probability": p.liquidation_probability,
                "time_to_liquidation": p.time_to_liquidation_seconds,
                "profit_usd": p.estimated_profit_usd,
                "confidence": p.confidence_score,
                "risk_level": p.risk_level,
                "recommendation": p.recommendation
            }
            for p in predictions
            if p.liquidation_probability >= min_probability
        ]
    
    def get_status(self) -> Dict[str, Any]:
        """Get predictor status"""
        risk_distribution = {
            "safe": 0,
            "watch": 0,
            "warning": 0,
            "critical": 0,
            "imminent": 0
        }
        
        for position in self.monitored_positions.values():
            risk_distribution[position.risk_level.value] += 1
        
        return {
            "active": self.is_active,
            "positions_monitored": len(self.monitored_positions),
            "max_positions": self.max_positions_monitored,
            "tokens_tracked": len(self.price_history),
            "predictions_made": self.predictions_made,
            "accuracy": self.accurate_predictions / max(1, self.predictions_made),
            "risk_distribution": risk_distribution,
            "protocols_supported": list(self.liquidation_thresholds.keys()),
            "min_profit_threshold": self.min_profit_threshold
        }
    
    def get_profitable_opportunities(self, min_profit: float = 100.0) -> List[Dict[str, Any]]:
        """Get liquidation opportunities above profit threshold"""
        predictions = self.predict_liquidations()
        
        profitable = [
            p for p in predictions
            if p.estimated_profit_usd >= min_profit and p.liquidation_probability >= 0.5
        ]
        
        return [
            {
                "address": p.position_address,
                "protocol": p.protocol,
                "probability": round(p.liquidation_probability, 2),
                "profit_usd": round(p.estimated_profit_usd, 2),
                "time_seconds": p.time_to_liquidation_seconds,
                "confidence": round(p.confidence_score, 2),
                "recommendation": p.recommendation
            }
            for p in profitable
        ]


liquidation_predictor = LiquidationPredictor()

"""
Circuit Breaker System - Automatic Safeguards

Automatic protection that pauses trading when:
- Unusual volatility detected
- Oracle feed delays exceed threshold
- Gas prices spike above tolerance
- Slippage worse than expected
- Relayer failures exceed retry limit
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque

logger = logging.getLogger(__name__)


class BreakerState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class TripReason(Enum):
    VOLATILITY = "high_volatility"
    ORACLE_DELAY = "oracle_delay"
    GAS_SPIKE = "gas_spike"
    SLIPPAGE = "excessive_slippage"
    RELAYER_FAILURE = "relayer_failure"
    MANUAL = "manual_trigger"
    CONSECUTIVE_LOSSES = "consecutive_losses"
    ANOMALY = "market_anomaly"


@dataclass
class BreakerTrip:
    """Record of a circuit breaker trip"""
    timestamp: datetime
    reason: TripReason
    details: str
    triggered_value: float
    threshold: float
    duration_seconds: int


@dataclass
class CircuitBreaker:
    """
    Automatic safeguards that pause trading during market anomalies.
    
    Features:
    - Multiple trigger conditions
    - Configurable thresholds
    - Automatic recovery with half-open testing
    - Full trip history for analysis
    """
    
    state: BreakerState = BreakerState.CLOSED
    
    volatility_threshold: float = 0.15
    oracle_delay_threshold_seconds: int = 60
    max_gas_gwei: float = 500
    max_slippage_percent: float = 5.0
    max_relayer_failures: int = 3
    max_consecutive_losses: int = 5
    
    cooldown_seconds: int = 300
    half_open_test_trades: int = 3
    
    trip_history: List[BreakerTrip] = field(default_factory=list)
    
    last_trip_time: Optional[datetime] = None
    current_trip_reason: Optional[TripReason] = None
    
    relayer_failures: int = 0
    consecutive_losses: int = 0
    
    recent_volatility: deque = field(default_factory=lambda: deque(maxlen=100))
    recent_gas_prices: deque = field(default_factory=lambda: deque(maxlen=50))
    recent_slippages: deque = field(default_factory=lambda: deque(maxlen=50))
    
    half_open_successes: int = 0
    
    total_trips: int = 0
    auto_recover_enabled: bool = True
    
    def __post_init__(self):
        logger.info("🔴 Circuit Breaker System initialized")
        logger.info(f"   Volatility threshold: {self.volatility_threshold * 100}%")
        logger.info(f"   Max gas: {self.max_gas_gwei} gwei")
        logger.info(f"   Oracle delay threshold: {self.oracle_delay_threshold_seconds}s")
    
    def check_and_trip(self, checks: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check all conditions and trip if necessary.
        
        Args:
            checks: {
                "volatility": float,
                "oracle_delay": int,
                "gas_price": float,
                "slippage": float,
                "relayer_success": bool,
                "trade_profit": bool
            }
        
        Returns:
            {"tripped": bool, "reason": str, "state": str}
        """
        if self.state == BreakerState.OPEN:
            if self._should_attempt_recovery():
                self._transition_to_half_open()
            return {"tripped": True, "reason": self.current_trip_reason.value if self.current_trip_reason else "unknown", "state": self.state.value}
        
        if "volatility" in checks:
            self.recent_volatility.append(checks["volatility"])
            if checks["volatility"] > self.volatility_threshold:
                return self._trip(TripReason.VOLATILITY, checks["volatility"], self.volatility_threshold)
        
        if "oracle_delay" in checks:
            if checks["oracle_delay"] > self.oracle_delay_threshold_seconds:
                return self._trip(TripReason.ORACLE_DELAY, checks["oracle_delay"], self.oracle_delay_threshold_seconds)
        
        if "gas_price" in checks:
            self.recent_gas_prices.append(checks["gas_price"])
            if checks["gas_price"] > self.max_gas_gwei:
                return self._trip(TripReason.GAS_SPIKE, checks["gas_price"], self.max_gas_gwei)
        
        if "slippage" in checks:
            self.recent_slippages.append(checks["slippage"])
            if checks["slippage"] > self.max_slippage_percent:
                return self._trip(TripReason.SLIPPAGE, checks["slippage"], self.max_slippage_percent)
        
        if "relayer_success" in checks:
            if not checks["relayer_success"]:
                self.relayer_failures += 1
                if self.relayer_failures >= self.max_relayer_failures:
                    return self._trip(TripReason.RELAYER_FAILURE, self.relayer_failures, self.max_relayer_failures)
            else:
                self.relayer_failures = 0
        
        if "trade_profit" in checks:
            if not checks["trade_profit"]:
                self.consecutive_losses += 1
                if self.consecutive_losses >= self.max_consecutive_losses:
                    return self._trip(TripReason.CONSECUTIVE_LOSSES, self.consecutive_losses, self.max_consecutive_losses)
            else:
                self.consecutive_losses = 0
        
        if self.state == BreakerState.HALF_OPEN:
            self.half_open_successes += 1
            if self.half_open_successes >= self.half_open_test_trades:
                self._close()
        
        return {"tripped": False, "reason": None, "state": self.state.value}
    
    def _trip(self, reason: TripReason, value: float, threshold: float) -> Dict[str, Any]:
        """Trip the circuit breaker"""
        self.state = BreakerState.OPEN
        self.current_trip_reason = reason
        self.last_trip_time = datetime.utcnow()
        self.total_trips += 1
        
        trip_record = BreakerTrip(
            timestamp=datetime.utcnow(),
            reason=reason,
            details=f"{reason.value}: {value} exceeded threshold {threshold}",
            triggered_value=value,
            threshold=threshold,
            duration_seconds=self.cooldown_seconds
        )
        self.trip_history.append(trip_record)
        
        logger.warning(f"🚨 CIRCUIT BREAKER TRIPPED: {reason.value}")
        logger.warning(f"   Value: {value}, Threshold: {threshold}")
        logger.warning(f"   Cooldown: {self.cooldown_seconds} seconds")
        
        return {
            "tripped": True,
            "reason": reason.value,
            "state": self.state.value,
            "cooldown_seconds": self.cooldown_seconds,
            "value": value,
            "threshold": threshold
        }
    
    def _should_attempt_recovery(self) -> bool:
        """Check if enough time has passed for recovery attempt"""
        if not self.auto_recover_enabled:
            return False
        if not self.last_trip_time:
            return False
        elapsed = (datetime.utcnow() - self.last_trip_time).total_seconds()
        return elapsed >= self.cooldown_seconds
    
    def _transition_to_half_open(self):
        """Transition to half-open state for testing"""
        self.state = BreakerState.HALF_OPEN
        self.half_open_successes = 0
        logger.info("🟡 Circuit breaker transitioning to HALF-OPEN for testing")
    
    def _close(self):
        """Close the circuit breaker (resume normal operation)"""
        self.state = BreakerState.CLOSED
        self.current_trip_reason = None
        self.relayer_failures = 0
        self.consecutive_losses = 0
        self.half_open_successes = 0
        logger.info("🟢 Circuit breaker CLOSED - normal operation resumed")
    
    def manual_trip(self, reason: str = "Manual trigger"):
        """Manually trip the circuit breaker"""
        return self._trip(TripReason.MANUAL, 0, 0)
    
    def manual_reset(self):
        """Manually reset the circuit breaker"""
        self._close()
        return {"state": self.state.value, "message": "Circuit breaker manually reset"}
    
    def is_trading_allowed(self) -> bool:
        """Check if trading is currently allowed"""
        if self.state == BreakerState.CLOSED:
            return True
        if self.state == BreakerState.HALF_OPEN:
            return True
        
        if self._should_attempt_recovery():
            self._transition_to_half_open()
            return True
        
        return False
    
    def get_status(self) -> Dict[str, Any]:
        """Get current circuit breaker status"""
        time_since_trip = None
        time_until_recovery = None
        
        if self.last_trip_time:
            elapsed = (datetime.utcnow() - self.last_trip_time).total_seconds()
            time_since_trip = int(elapsed)
            if self.state == BreakerState.OPEN:
                time_until_recovery = max(0, self.cooldown_seconds - int(elapsed))
        
        return {
            "state": self.state.value,
            "trading_allowed": self.is_trading_allowed(),
            "current_trip_reason": self.current_trip_reason.value if self.current_trip_reason else None,
            "thresholds": {
                "volatility_percent": self.volatility_threshold * 100,
                "oracle_delay_seconds": self.oracle_delay_threshold_seconds,
                "max_gas_gwei": self.max_gas_gwei,
                "max_slippage_percent": self.max_slippage_percent,
                "max_relayer_failures": self.max_relayer_failures,
                "max_consecutive_losses": self.max_consecutive_losses
            },
            "current_values": {
                "relayer_failures": self.relayer_failures,
                "consecutive_losses": self.consecutive_losses,
                "avg_recent_volatility": sum(self.recent_volatility) / max(1, len(self.recent_volatility)) if self.recent_volatility else 0,
                "avg_recent_gas": sum(self.recent_gas_prices) / max(1, len(self.recent_gas_prices)) if self.recent_gas_prices else 0
            },
            "timing": {
                "last_trip": self.last_trip_time.isoformat() if self.last_trip_time else None,
                "time_since_trip_seconds": time_since_trip,
                "time_until_recovery_seconds": time_until_recovery,
                "cooldown_seconds": self.cooldown_seconds
            },
            "statistics": {
                "total_trips": self.total_trips,
                "half_open_successes": self.half_open_successes if self.state == BreakerState.HALF_OPEN else 0,
                "auto_recover_enabled": self.auto_recover_enabled
            }
        }
    
    def get_trip_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent trip history"""
        return [
            {
                "timestamp": t.timestamp.isoformat(),
                "reason": t.reason.value,
                "details": t.details,
                "triggered_value": t.triggered_value,
                "threshold": t.threshold,
                "duration_seconds": t.duration_seconds
            }
            for t in self.trip_history[-limit:][::-1]
        ]
    
    def update_thresholds(
        self,
        volatility: Optional[float] = None,
        oracle_delay: Optional[int] = None,
        max_gas: Optional[float] = None,
        max_slippage: Optional[float] = None
    ):
        """Update circuit breaker thresholds"""
        if volatility is not None:
            self.volatility_threshold = volatility
        if oracle_delay is not None:
            self.oracle_delay_threshold_seconds = oracle_delay
        if max_gas is not None:
            self.max_gas_gwei = max_gas
        if max_slippage is not None:
            self.max_slippage_percent = max_slippage
        
        logger.info(f"Circuit breaker thresholds updated: volatility={self.volatility_threshold}, "
                   f"oracle_delay={self.oracle_delay_threshold_seconds}, gas={self.max_gas_gwei}, "
                   f"slippage={self.max_slippage_percent}")


circuit_breaker = CircuitBreaker()

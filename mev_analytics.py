"""
MEV Analytics Dashboard - Track Profitability Metrics

Comprehensive analytics for MEV extraction performance:
- Opportunities detected vs executed
- Average profit per opportunity type
- Success rate by relayer
- Gas efficiency ratio
- Hourly/daily profit aggregation
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
from enum import Enum
import statistics

logger = logging.getLogger(__name__)


class MEVType(Enum):
    SANDWICH = "sandwich"
    FRONTRUN = "frontrun"
    BACKRUN = "backrun"
    LIQUIDATION = "liquidation"
    ARBITRAGE = "arbitrage"


class RelayerName(Enum):
    GELATO = "gelato"
    FLASHBOTS = "flashbots"
    ERC4337 = "erc4337"


@dataclass
class MEVExecution:
    """Record of an MEV execution attempt"""
    id: str
    timestamp: datetime
    mev_type: MEVType
    relayer: RelayerName
    chain_id: int
    success: bool
    profit_eth: float
    gas_used: int
    gas_price_gwei: float
    gas_cost_eth: float
    net_profit_eth: float
    victim_tx: Optional[str] = None
    execution_time_ms: int = 0
    error_message: str = ""


@dataclass
class MEVAnalytics:
    """
    Analytics dashboard for MEV extraction performance.
    
    Tracks:
    - All execution attempts and outcomes
    - Profit metrics by type, relayer, chain
    - Time-series data for trends
    - Efficiency ratios and success rates
    """
    
    executions: List[MEVExecution] = field(default_factory=list)
    
    opportunities_detected: int = 0
    opportunities_executed: int = 0
    opportunities_skipped: int = 0
    
    total_profit_eth: float = 0.0
    total_gas_spent_eth: float = 0.0
    
    profits_by_type: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    profits_by_relayer: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    profits_by_chain: Dict[int, float] = field(default_factory=lambda: defaultdict(float))
    
    success_by_relayer: Dict[str, Dict[str, int]] = field(default_factory=lambda: defaultdict(lambda: {"success": 0, "fail": 0}))
    
    hourly_profits: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    daily_profits: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    
    def __post_init__(self):
        logger.info("📊 MEV Analytics Dashboard initialized")
    
    def record_opportunity_detected(self, mev_type: str):
        """Record when an opportunity is detected"""
        self.opportunities_detected += 1
        logger.debug(f"Opportunity detected: {mev_type} (total: {self.opportunities_detected})")
    
    def record_opportunity_skipped(self, mev_type: str, reason: str):
        """Record when an opportunity is skipped"""
        self.opportunities_skipped += 1
        logger.debug(f"Opportunity skipped: {mev_type} - {reason}")
    
    def record_execution(
        self,
        execution_id: str,
        mev_type: MEVType,
        relayer: RelayerName,
        chain_id: int,
        success: bool,
        profit_eth: float,
        gas_used: int,
        gas_price_gwei: float,
        execution_time_ms: int = 0,
        victim_tx: Optional[str] = None,
        error_message: str = ""
    ):
        """Record an MEV execution attempt"""
        gas_cost_eth = (gas_used * gas_price_gwei * 1e-9)
        net_profit = profit_eth - gas_cost_eth if success else -gas_cost_eth
        
        execution = MEVExecution(
            id=execution_id,
            timestamp=datetime.utcnow(),
            mev_type=mev_type,
            relayer=relayer,
            chain_id=chain_id,
            success=success,
            profit_eth=profit_eth,
            gas_used=gas_used,
            gas_price_gwei=gas_price_gwei,
            gas_cost_eth=gas_cost_eth,
            net_profit_eth=net_profit,
            victim_tx=victim_tx,
            execution_time_ms=execution_time_ms,
            error_message=error_message
        )
        
        self.executions.append(execution)
        self.opportunities_executed += 1
        
        if success:
            self.total_profit_eth += net_profit
            self.profits_by_type[mev_type.value] += net_profit
            self.profits_by_relayer[relayer.value] += net_profit
            self.profits_by_chain[chain_id] += net_profit
            self.success_by_relayer[relayer.value]["success"] += 1
            
            hour_key = execution.timestamp.strftime("%Y-%m-%d-%H")
            day_key = execution.timestamp.strftime("%Y-%m-%d")
            self.hourly_profits[hour_key] += net_profit
            self.daily_profits[day_key] += net_profit
        else:
            self.success_by_relayer[relayer.value]["fail"] += 1
        
        self.total_gas_spent_eth += gas_cost_eth
        
        logger.info(f"📈 Execution recorded: {mev_type.value} via {relayer.value} - "
                   f"{'SUCCESS' if success else 'FAILED'} - Net: {net_profit:.6f} ETH")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get overall analytics summary"""
        successful_executions = [e for e in self.executions if e.success]
        
        avg_profit = statistics.mean([e.net_profit_eth for e in successful_executions]) if successful_executions else 0
        avg_gas = statistics.mean([e.gas_cost_eth for e in successful_executions]) if successful_executions else 0
        avg_execution_time = statistics.mean([e.execution_time_ms for e in successful_executions]) if successful_executions else 0
        
        success_rate = len(successful_executions) / max(1, len(self.executions)) * 100
        
        gas_efficiency = (self.total_profit_eth / max(0.0001, self.total_gas_spent_eth)) if self.total_gas_spent_eth > 0 else 0
        
        return {
            "overview": {
                "opportunities_detected": self.opportunities_detected,
                "opportunities_executed": self.opportunities_executed,
                "opportunities_skipped": self.opportunities_skipped,
                "execution_rate": self.opportunities_executed / max(1, self.opportunities_detected) * 100
            },
            "profitability": {
                "total_profit_eth": round(self.total_profit_eth, 8),
                "total_gas_spent_eth": round(self.total_gas_spent_eth, 8),
                "net_profit_eth": round(self.total_profit_eth - self.total_gas_spent_eth, 8),
                "average_profit_per_execution": round(avg_profit, 8),
                "average_gas_per_execution": round(avg_gas, 8)
            },
            "efficiency": {
                "success_rate_percent": round(success_rate, 2),
                "gas_efficiency_ratio": round(gas_efficiency, 2),
                "average_execution_time_ms": round(avg_execution_time, 2)
            },
            "by_type": dict(self.profits_by_type),
            "by_relayer": dict(self.profits_by_relayer),
            "by_chain": dict(self.profits_by_chain),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_relayer_stats(self) -> Dict[str, Any]:
        """Get detailed stats by relayer"""
        stats = {}
        for relayer in RelayerName:
            relayer_executions = [e for e in self.executions if e.relayer == relayer]
            successful = [e for e in relayer_executions if e.success]
            
            stats[relayer.value] = {
                "total_executions": len(relayer_executions),
                "successful": len(successful),
                "failed": len(relayer_executions) - len(successful),
                "success_rate": len(successful) / max(1, len(relayer_executions)) * 100,
                "total_profit_eth": sum(e.net_profit_eth for e in successful),
                "avg_profit_eth": statistics.mean([e.net_profit_eth for e in successful]) if successful else 0,
                "avg_gas_eth": statistics.mean([e.gas_cost_eth for e in successful]) if successful else 0
            }
        return stats
    
    def get_type_stats(self) -> Dict[str, Any]:
        """Get detailed stats by MEV type"""
        stats = {}
        for mev_type in MEVType:
            type_executions = [e for e in self.executions if e.mev_type == mev_type]
            successful = [e for e in type_executions if e.success]
            
            stats[mev_type.value] = {
                "total_executions": len(type_executions),
                "successful": len(successful),
                "success_rate": len(successful) / max(1, len(type_executions)) * 100,
                "total_profit_eth": sum(e.net_profit_eth for e in successful),
                "avg_profit_eth": statistics.mean([e.net_profit_eth for e in successful]) if successful else 0,
                "most_profitable": max([e.net_profit_eth for e in successful]) if successful else 0
            }
        return stats
    
    def get_time_series(self, period: str = "hourly") -> Dict[str, Any]:
        """Get time series profit data"""
        if period == "hourly":
            data = dict(sorted(self.hourly_profits.items())[-24:])
        else:
            data = dict(sorted(self.daily_profits.items())[-30:])
        
        return {
            "period": period,
            "data": data,
            "total": sum(data.values()),
            "average": statistics.mean(data.values()) if data else 0,
            "peak": max(data.values()) if data else 0,
            "peak_period": max(data, key=data.get) if data else None
        }
    
    def get_recent_executions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent execution history"""
        return [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat(),
                "type": e.mev_type.value,
                "relayer": e.relayer.value,
                "chain_id": e.chain_id,
                "success": e.success,
                "profit_eth": round(e.profit_eth, 8),
                "gas_cost_eth": round(e.gas_cost_eth, 8),
                "net_profit_eth": round(e.net_profit_eth, 8),
                "execution_time_ms": e.execution_time_ms,
                "error": e.error_message if not e.success else None
            }
            for e in self.executions[-limit:][::-1]
        ]
    
    def get_chain_stats(self) -> Dict[str, Any]:
        """Get stats by blockchain"""
        chain_names = {
            1: "Ethereum",
            42161: "Arbitrum",
            10: "Optimism",
            8453: "Base",
            137: "Polygon",
            43114: "Avalanche"
        }
        
        stats = {}
        for chain_id in set(e.chain_id for e in self.executions):
            chain_executions = [e for e in self.executions if e.chain_id == chain_id]
            successful = [e for e in chain_executions if e.success]
            
            stats[chain_names.get(chain_id, f"Chain {chain_id}")] = {
                "chain_id": chain_id,
                "total_executions": len(chain_executions),
                "successful": len(successful),
                "success_rate": len(successful) / max(1, len(chain_executions)) * 100,
                "total_profit_eth": sum(e.net_profit_eth for e in successful),
                "avg_gas_gwei": statistics.mean([e.gas_price_gwei for e in chain_executions]) if chain_executions else 0
            }
        return stats


mev_analytics = MEVAnalytics()

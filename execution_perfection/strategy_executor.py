"""
Strategy Executor
Executes various arbitrage strategies based on market conditions.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StrategyType(Enum):
    TRIANGULAR_ARBITRAGE = "triangular_arbitrage"
    CROSS_CHAIN_ARBITRAGE = "cross_chain_arbitrage"
    STATISTICAL_ARBITRAGE = "statistical_arbitrage"
    VOLATILITY_ARBITRAGE = "volatility_arbitrage"
    LIQUIDITY_ARBITRAGE = "liquidity_arbitrage"
    MEV_ARBITRAGE = "mev_arbitrage"


@dataclass
class StrategyConfig:
    strategy_type: StrategyType
    capital_allocation: float
    risk_tolerance: float
    profit_target: float
    stop_loss: float
    priority_score: float
    active: bool


@dataclass
class ExecutionResult:
    strategy_type: StrategyType
    profit: float
    success: bool
    execution_time: float
    gas_used: Optional[float] = None


class StrategyExecutor:
    """Executes trading strategies."""
    
    def __init__(self):
        self.active_strategies: Dict[str, StrategyConfig] = {}
        self.execution_history: List[ExecutionResult] = []
        self.performance_metrics: Dict[str, Dict[str, float]] = {}
        self.status = "initialized"
    
    async def initialize(self):
        """Initialize the executor."""
        logger.info("Initializing Strategy Executor...")
        self.status = "active"
        return True
    
    async def execute_triangular_arbitrage(
        self,
        token_a: str,
        token_b: str,
        token_c: str,
        amount: float
    ) -> ExecutionResult:
        """Execute A->B->C->A triangular arbitrage."""
        
        start_time = datetime.utcnow()
        
        try:
            logger.info(f"Executing triangular arbitrage: {token_a}->{token_b}->{token_c}->{token_a}")
            
            # Simulate execution
            profit = amount * 0.005  # 0.5% profit assumption
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            result = ExecutionResult(
                strategy_type=StrategyType.TRIANGULAR_ARBITRAGE,
                profit=profit,
                success=True,
                execution_time=execution_time
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.TRIANGULAR_ARBITRAGE, profit, True)
            
            logger.info(f"Triangular arbitrage completed: ${profit:.2f} profit")
            
            return result
            
        except Exception as e:
            logger.error(f"Triangular arbitrage failed: {e}")
            
            result = ExecutionResult(
                strategy_type=StrategyType.TRIANGULAR_ARBITRAGE,
                profit=0,
                success=False,
                execution_time=(datetime.utcnow() - start_time).total_seconds()
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.TRIANGULAR_ARBITRAGE, 0, False)
            
            return result
    
    async def execute_cross_chain_arbitrage(
        self,
        source_chain: str,
        dest_chain: str,
        token: str,
        amount: float
    ) -> ExecutionResult:
        """Execute cross-chain arbitrage."""
        
        start_time = datetime.utcnow()
        
        try:
            logger.info(f"Executing cross-chain arbitrage: {source_chain} -> {dest_chain} ({token})")
            
            # Simulate execution with bridge and execution
            profit = amount * 0.003  # 0.3% profit (lower due to bridge costs)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            result = ExecutionResult(
                strategy_type=StrategyType.CROSS_CHAIN_ARBITRAGE,
                profit=profit,
                success=True,
                execution_time=execution_time
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.CROSS_CHAIN_ARBITRAGE, profit, True)
            
            logger.info(f"Cross-chain arbitrage completed: ${profit:.2f} profit")
            
            return result
            
        except Exception as e:
            logger.error(f"Cross-chain arbitrage failed: {e}")
            
            result = ExecutionResult(
                strategy_type=StrategyType.CROSS_CHAIN_ARBITRAGE,
                profit=0,
                success=False,
                execution_time=(datetime.utcnow() - start_time).total_seconds()
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.CROSS_CHAIN_ARBITRAGE, 0, False)
            
            return result
    
    async def execute_statistical_arbitrage(
        self,
        token_pair_a: str,
        token_pair_b: str,
        amount: float
    ) -> ExecutionResult:
        """Execute pairs trading/statistical arbitrage."""
        
        start_time = datetime.utcnow()
        
        try:
            logger.info(f"Executing statistical arbitrage: {token_pair_a} vs {token_pair_b}")
            
            # Simulate mean reversion trading
            profit = amount * 0.002  # 0.2% profit
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            result = ExecutionResult(
                strategy_type=StrategyType.STATISTICAL_ARBITRAGE,
                profit=profit,
                success=True,
                execution_time=execution_time
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.STATISTICAL_ARBITRAGE, profit, True)
            
            logger.info(f"Statistical arbitrage completed: ${profit:.2f} profit")
            
            return result
            
        except Exception as e:
            logger.error(f"Statistical arbitrage failed: {e}")
            
            result = ExecutionResult(
                strategy_type=StrategyType.STATISTICAL_ARBITRAGE,
                profit=0,
                success=False,
                execution_time=(datetime.utcnow() - start_time).total_seconds()
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.STATISTICAL_ARBITRAGE, 0, False)
            
            return result
    
    async def execute_liquidity_arbitrage(
        self,
        dex_a: str,
        dex_b: str,
        token: str,
        amount: float
    ) -> ExecutionResult:
        """Execute liquidity pool arbitrage."""
        
        start_time = datetime.utcnow()
        
        try:
            logger.info(f"Executing liquidity arbitrage: {dex_a} vs {dex_b}")
            
            # Simulate liquidity imbalance exploitation
            profit = amount * 0.004  # 0.4% profit
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            result = ExecutionResult(
                strategy_type=StrategyType.LIQUIDITY_ARBITRAGE,
                profit=profit,
                success=True,
                execution_time=execution_time
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.LIQUIDITY_ARBITRAGE, profit, True)
            
            logger.info(f"Liquidity arbitrage completed: ${profit:.2f} profit")
            
            return result
            
        except Exception as e:
            logger.error(f"Liquidity arbitrage failed: {e}")
            
            result = ExecutionResult(
                strategy_type=StrategyType.LIQUIDITY_ARBITRAGE,
                profit=0,
                success=False,
                execution_time=(datetime.utcnow() - start_time).total_seconds()
            )
            
            self.execution_history.append(result)
            self._update_performance(StrategyType.LIQUIDITY_ARBITRAGE, 0, False)
            
            return result
    
    def _update_performance(
        self,
        strategy_type: StrategyType,
        profit: float,
        success: bool
    ):
        """Update performance metrics for a strategy."""
        
        strategy_name = strategy_type.value
        
        if strategy_name not in self.performance_metrics:
            self.performance_metrics[strategy_name] = {
                "total_profit": 0.0,
                "total_trades": 0,
                "successful_trades": 0,
                "failed_trades": 0,
                "average_profit": 0.0,
                "success_rate": 0.0
            }
        
        metrics = self.performance_metrics[strategy_name]
        
        metrics["total_profit"] += profit
        metrics["total_trades"] += 1
        
        if success:
            metrics["successful_trades"] += 1
        else:
            metrics["failed_trades"] += 1
        
        metrics["average_profit"] = metrics["total_profit"] / metrics["total_trades"]
        metrics["success_rate"] = (metrics["successful_trades"] / metrics["total_trades"] * 100)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        
        total_profit = sum(e.profit for e in self.execution_history)
        successful = sum(1 for e in self.execution_history if e.success)
        total = len(self.execution_history)
        
        return {
            "status": self.status,
            "total_executions": total,
            "successful_executions": successful,
            "failed_executions": total - successful,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "total_profit": total_profit,
            "average_profit_per_execution": total_profit / total if total > 0 else 0,
            "strategy_performance": self.performance_metrics
        }
    
    def get_recent_executions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent execution history."""
        
        return [
            {
                "strategy": e.strategy_type.value,
                "profit": e.profit,
                "success": e.success,
                "execution_time": e.execution_time
            }
            for e in self.execution_history[-limit:]
        ]

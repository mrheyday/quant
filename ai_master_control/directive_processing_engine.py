"""
Directive Processing Engine
Converts user text into executable AI commands.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4
    IMMEDIATE = 5


class Intent(Enum):
    EXECUTE_TRADE = "execute_trade"
    ANALYZE_MARKET = "analyze_market"
    FIND_ARBITRAGE = "find_arbitrage"
    OPTIMIZE_PORTFOLIO = "optimize_portfolio"
    MONITOR_POSITION = "monitor_position"
    RISK_ASSESSMENT = "risk_assessment"
    WITHDRAW_FUNDS = "withdraw_funds"
    CROSS_CHAIN_TRANSFER = "cross_chain_transfer"
    UNKNOWN = "unknown"


@dataclass
class Command:
    intent: Intent
    parameters: Dict[str, Any]
    priority: Priority
    timestamp: datetime
    required_modules: List[str]
    status: str = "pending"
    execution_result: Optional[Dict[str, Any]] = None


class DirectiveEngine:
    """Process user directives into executable AI commands."""
    
    def __init__(self):
        self.directive_history: List[Command] = []
        self.performance_metrics: Dict[str, Any] = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "average_processing_time_ms": 0
        }
        self.intent_keywords: Dict[str, List[str]] = {
            "execute_trade": ["buy", "sell", "trade", "swap", "exchange"],
            "analyze_market": ["analyze", "check", "status", "price", "market"],
            "find_arbitrage": ["arbitrage", "opportunity", "profit", "spread", "difference"],
            "optimize_portfolio": ["optimize", "rebalance", "allocate", "portfolio"],
            "monitor_position": ["monitor", "watch", "track", "position"],
            "risk_assessment": ["risk", "assess", "evaluate", "danger", "exposure"],
            "withdraw_funds": ["withdraw", "transfer out", "cash out", "exit"],
            "cross_chain_transfer": ["bridge", "cross-chain", "transfer", "move chain"]
        }
        self.module_requirements: Dict[str, List[str]] = {
            "execute_trade": ["execution_perfection", "zero_capital_engine"],
            "analyze_market": ["intelligence_supremacy"],
            "find_arbitrage": ["intelligence_supremacy", "cross_chain_domination"],
            "optimize_portfolio": ["wealth_accumulation_module", "adaptive_learning_core"],
            "monitor_position": ["intelligence_supremacy"],
            "risk_assessment": ["security_invulnerability", "intelligence_supremacy"],
            "withdraw_funds": ["stealth_anonymity_system", "security_invulnerability"],
            "cross_chain_transfer": ["cross_chain_domination"]
        }
        self.status = "initialized"
    
    async def initialize(self):
        """Initialize the directive engine."""
        logger.info("Initializing Directive Processing Engine...")
        self.status = "active"
        return True
    
    def process_user_directive(self, raw_directive: str) -> Command:
        """Convert user text into executable AI commands."""
        start_time = datetime.now()
        
        # Natural language processing for command interpretation
        intent = self.analyze_intent(raw_directive)
        parameters = self.extract_parameters(raw_directive)
        priority = self.assess_priority(intent, raw_directive)
        required_modules = self.determine_required_modules(intent)
        
        command = Command(
            intent=intent,
            parameters=parameters,
            priority=priority,
            timestamp=datetime.now(),
            required_modules=required_modules
        )
        
        # Track metrics
        self.directive_history.append(command)
        self.performance_metrics["total_processed"] += 1
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        self._update_average_processing_time(processing_time)
        
        logger.info(f"Processed directive: intent={intent.value}, priority={priority.value}")
        
        return command
    
    def analyze_intent(self, raw_directive: str) -> Intent:
        """Analyze the intent from raw directive text."""
        directive_lower = raw_directive.lower()
        
        for intent_name, keywords in self.intent_keywords.items():
            for keyword in keywords:
                if keyword in directive_lower:
                    return Intent(intent_name)
        
        return Intent.UNKNOWN
    
    def extract_parameters(self, raw_directive: str) -> Dict[str, Any]:
        """Extract parameters from the directive text."""
        params: Dict[str, Any] = {
            "raw_text": raw_directive,
            "tokens": raw_directive.split(),
            "length": len(raw_directive)
        }
        
        # Extract numeric values
        import re
        numbers = re.findall(r'\d+\.?\d*', raw_directive)
        if numbers:
            params["numeric_values"] = [float(n) for n in numbers]
        
        # Extract potential token/asset symbols (uppercase words 2-5 chars)
        symbols = re.findall(r'\b[A-Z]{2,5}\b', raw_directive)
        if symbols:
            params["asset_symbols"] = symbols
        
        # Extract chain names
        chains = ["ethereum", "arbitrum", "optimism", "base", "polygon", "bsc", "avalanche"]
        found_chains = [c for c in chains if c in raw_directive.lower()]
        if found_chains:
            params["chains"] = found_chains
        
        return params
    
    def assess_priority(self, intent: Intent, raw_directive: str) -> Priority:
        """Assess the priority level of the command."""
        directive_lower = raw_directive.lower()
        
        # Immediate priority keywords
        if any(word in directive_lower for word in ["urgent", "now", "immediately", "asap", "emergency"]):
            return Priority.IMMEDIATE
        
        # Critical priority for withdrawals and risk
        if intent in [Intent.WITHDRAW_FUNDS, Intent.RISK_ASSESSMENT]:
            return Priority.CRITICAL
        
        # High priority for trades and arbitrage
        if intent in [Intent.EXECUTE_TRADE, Intent.FIND_ARBITRAGE]:
            return Priority.HIGH
        
        # Medium priority for analysis and monitoring
        if intent in [Intent.ANALYZE_MARKET, Intent.MONITOR_POSITION]:
            return Priority.MEDIUM
        
        return Priority.LOW
    
    def determine_required_modules(self, intent: Intent) -> List[str]:
        """Determine which modules are required for this intent."""
        return self.module_requirements.get(intent.value, ["ai_master_control"])
    
    def _update_average_processing_time(self, new_time_ms: float):
        """Update rolling average of processing time."""
        total = self.performance_metrics["total_processed"]
        current_avg = self.performance_metrics["average_processing_time_ms"]
        
        # Rolling average calculation
        new_avg = ((current_avg * (total - 1)) + new_time_ms) / total
        self.performance_metrics["average_processing_time_ms"] = new_avg
    
    def get_directive_history(self, limit: int = 100) -> List[Command]:
        """Get recent directive history."""
        return self.directive_history[-limit:]
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        return {
            **self.performance_metrics,
            "status": self.status,
            "history_size": len(self.directive_history)
        }

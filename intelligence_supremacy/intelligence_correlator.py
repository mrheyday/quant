"""
Intelligence Correlator
Correlates intelligence and identifies patterns.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import statistics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class IntelligenceRecord:
    intel_id: str
    opportunity_type: str
    profit_potential: float
    risk_level: float
    market_conditions: Dict[str, float]
    temporal_patterns: List[float]
    timestamp: datetime


@dataclass
class Correlation:
    intel_a_id: str
    intel_b_id: str
    correlation_score: float
    confidence: float


class IntelligenceCorrelator:
    """Correlates intelligence and identifies patterns."""
    
    def __init__(self):
        self.intelligence_records: List[IntelligenceRecord] = []
        self.correlations: List[Correlation] = []
        self.pattern_database: Dict[str, List[IntelligenceRecord]] = {}
        self.status = "initialized"
    
    async def initialize(self):
        """Initialize correlator."""
        logger.info("Initializing Intelligence Correlator...")
        self.status = "active"
        return True
    
    async def correlate_intelligence(
        self,
        new_intel: IntelligenceRecord
    ) -> Tuple[IntelligenceRecord, List[Correlation]]:
        """Correlate new intelligence with existing patterns."""
        
        # Find similar historical patterns
        similar_patterns = await self._find_similar_patterns(new_intel)
        
        # Calculate correlations
        correlations = []
        for pattern in similar_patterns:
            correlation_score = self._calculate_correlation(new_intel, pattern)
            confidence = self._calculate_pattern_confidence(pattern)
            
            if correlation_score > 0.7:  # High correlation threshold
                corr = Correlation(
                    intel_a_id=new_intel.intel_id,
                    intel_b_id=pattern.intel_id,
                    correlation_score=correlation_score,
                    confidence=confidence
                )
                correlations.append(corr)
                self.correlations.append(corr)
        
        # Enhance intelligence with correlated data
        enhanced_intel = await self._enhance_with_correlation(new_intel, correlations)
        
        # Store intelligence
        self.intelligence_records.append(enhanced_intel)
        
        return enhanced_intel, correlations
    
    async def _find_similar_patterns(
        self,
        intel: IntelligenceRecord,
        limit: int = 20
    ) -> List[IntelligenceRecord]:
        """Find similar historical patterns."""
        
        similar = []
        
        # Search for patterns by opportunity type
        if intel.opportunity_type in self.pattern_database:
            similar = self.pattern_database[intel.opportunity_type][-limit:]
        
        # If not enough similar patterns, search all records
        if len(similar) < 5:
            similar = [
                rec for rec in self.intelligence_records[-100:]
                if rec.opportunity_type == intel.opportunity_type
            ]
        
        return similar
    
    def _calculate_correlation(
        self,
        intel_a: IntelligenceRecord,
        intel_b: IntelligenceRecord
    ) -> float:
        """Calculate multi-dimensional correlation."""
        
        factors = []
        
        # Profit potential correlation
        if intel_a.profit_potential > 0 and intel_b.profit_potential > 0:
            profit_diff = abs(intel_a.profit_potential - intel_b.profit_potential) / max(
                intel_a.profit_potential, intel_b.profit_potential
            )
            profit_corr = 1.0 - profit_diff
            factors.append(profit_corr)
        
        # Risk level correlation
        if intel_a.risk_level > 0 and intel_b.risk_level > 0:
            risk_diff = abs(intel_a.risk_level - intel_b.risk_level) / max(
                intel_a.risk_level, intel_b.risk_level
            )
            risk_corr = 1.0 - risk_diff
            factors.append(risk_corr)
        
        # Market conditions correlation
        if intel_a.market_conditions and intel_b.market_conditions:
            common_keys = set(intel_a.market_conditions.keys()) & set(intel_b.market_conditions.keys())
            if common_keys:
                market_corrs = []
                for key in common_keys:
                    val_a = intel_a.market_conditions[key]
                    val_b = intel_b.market_conditions[key]
                    if max(val_a, val_b) > 0:
                        diff = abs(val_a - val_b) / max(val_a, val_b)
                        market_corrs.append(1.0 - diff)
                
                if market_corrs:
                    factors.append(statistics.mean(market_corrs))
        
        # Type correlation
        if intel_a.opportunity_type == intel_b.opportunity_type:
            factors.append(0.9)
        
        # Calculate mean correlation
        if factors:
            return statistics.mean(factors)
        else:
            return 0.5
    
    def _calculate_pattern_confidence(self, pattern: IntelligenceRecord) -> float:
        """Calculate confidence in a pattern."""
        
        # Base confidence on recency and consistency
        age_hours = (datetime.utcnow() - pattern.timestamp).total_seconds() / 3600
        
        # Newer patterns have higher confidence
        recency_factor = max(0.3, 1.0 - (age_hours / 168))  # Decay over 1 week
        
        # Consistency factor
        if pattern.temporal_patterns:
            consistency = 1.0 - (statistics.stdev(pattern.temporal_patterns) / 
                                max(1, statistics.mean(pattern.temporal_patterns)))
            consistency_factor = max(0.3, consistency)
        else:
            consistency_factor = 0.7
        
        return (recency_factor * 0.5 + consistency_factor * 0.5) * 100
    
    async def _enhance_with_correlation(
        self,
        intel: IntelligenceRecord,
        correlations: List[Correlation]
    ) -> IntelligenceRecord:
        """Enhance intelligence based on correlations."""
        
        if correlations:
            # Calculate average confidence and correlation from similar patterns
            avg_correlation = statistics.mean([c.correlation_score for c in correlations])
            avg_confidence = statistics.mean([c.confidence for c in correlations])
            
            # Boost profit estimate with correlation data
            enhancement_factor = 1.0 + (avg_correlation * 0.2)
            intel.profit_potential *= enhancement_factor
            
            logger.info(
                f"Intelligence enhanced: {intel.intel_id} "
                f"(correlation: {avg_correlation:.2f}, confidence: {avg_confidence:.1f}%)"
            )
        
        return intel
    
    def record_pattern(self, intel: IntelligenceRecord):
        """Record an intelligence record as a pattern."""
        opp_type = intel.opportunity_type
        
        if opp_type not in self.pattern_database:
            self.pattern_database[opp_type] = []
        
        self.pattern_database[opp_type].append(intel)
        
        # Keep only recent patterns
        if len(self.pattern_database[opp_type]) > 1000:
            self.pattern_database[opp_type] = self.pattern_database[opp_type][-1000:]
    
    def get_correlation_summary(self) -> Dict[str, Any]:
        """Get correlation summary."""
        
        high_corr = [c for c in self.correlations if c.correlation_score > 0.8]
        medium_corr = [c for c in self.correlations if 0.7 <= c.correlation_score <= 0.8]
        
        return {
            "status": self.status,
            "total_records": len(self.intelligence_records),
            "total_correlations": len(self.correlations),
            "high_correlations": len(high_corr),
            "medium_correlations": len(medium_corr),
            "pattern_types": len(self.pattern_database),
            "avg_correlation_score": (
                statistics.mean([c.correlation_score for c in self.correlations])
                if self.correlations else 0
            )
        }
    
    def get_top_patterns(self, limit: int = 10) -> Dict[str, List[IntelligenceRecord]]:
        """Get top patterns by record count."""
        return {
            opp_type: records[-limit:]
            for opp_type, records in sorted(
                self.pattern_database.items(),
                key=lambda x: len(x[1]),
                reverse=True
            )
        }

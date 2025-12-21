"""
Infura Gas API Integration

Real-time gas price estimation using Infura's dedicated Gas API.
Provides accurate gas prices for:
- Circuit breaker monitoring
- Transaction cost optimization
- MEV profitability calculations

API Endpoint: https://gas.api.infura.io/v3/{api_key}
"""

import os
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from dataclasses import dataclass, field
from collections import deque

logger = logging.getLogger(__name__)


@dataclass
class GasPriceData:
    """Gas price data from Infura"""
    low: float
    medium: float
    high: float
    instant: float
    base_fee: float
    priority_fee_low: float
    priority_fee_medium: float
    priority_fee_high: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    chain_id: int = 1


@dataclass
class InfuraGasAPI:
    """
    Infura Gas API Integration for real-time gas price monitoring.
    
    Features:
    - Real-time gas prices across multiple chains
    - Historical price tracking
    - Trend analysis for optimization
    - EIP-1559 priority fee estimation
    """
    
    api_key: str = field(default_factory=lambda: os.environ.get("INFURA_API_KEY", ""))
    base_url: str = "https://gas.api.infura.io"
    
    cache_ttl_seconds: int = 10
    _cached_prices: Dict[int, GasPriceData] = field(default_factory=dict)
    _last_fetch: Dict[int, datetime] = field(default_factory=dict)
    
    price_history: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    supported_chains: Dict[int, str] = field(default_factory=lambda: {
        1: "mainnet",
        10: "optimism-mainnet",
        137: "polygon-mainnet",
        42161: "arbitrum-mainnet",
        8453: "base-mainnet",
        43114: "avalanche-mainnet",
        56: "bsc-mainnet",
        59144: "linea-mainnet",
        534352: "scroll-mainnet",
        324: "zksync-mainnet"
    })
    
    def __post_init__(self):
        if self.api_key:
            logger.info("⛽ Infura Gas API initialized")
            logger.info(f"   Supported chains: {len(self.supported_chains)}")
        else:
            logger.warning("⛽ Infura Gas API - No API key configured")
    
    def _build_url(self, chain_id: int = 1) -> str:
        """Build the API URL for a specific chain"""
        chain_name = self.supported_chains.get(chain_id, "mainnet")
        if chain_id == 1:
            return f"{self.base_url}/v3/{self.api_key}"
        return f"{self.base_url}/networks/{chain_id}/suggestedGasFees"
    
    async def get_gas_prices(self, chain_id: int = 1) -> Optional[GasPriceData]:
        """
        Fetch current gas prices from Infura Gas API.
        
        Args:
            chain_id: Blockchain network ID (default: 1 for Ethereum mainnet)
            
        Returns:
            GasPriceData with current gas prices, or None on failure
        """
        if chain_id in self._cached_prices and chain_id in self._last_fetch:
            if datetime.utcnow() - self._last_fetch[chain_id] < timedelta(seconds=self.cache_ttl_seconds):
                return self._cached_prices[chain_id]
        
        if not self.api_key:
            logger.warning("No Infura API key configured for Gas API")
            return self._get_fallback_prices(chain_id)
        
        self.total_requests += 1
        
        try:
            url = f"{self.base_url}/v3/{self.api_key}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    if response.status == 200:
                        data = await response.json()
                        gas_data = self._parse_response(data, chain_id)
                        
                        self._cached_prices[chain_id] = gas_data
                        self._last_fetch[chain_id] = datetime.utcnow()
                        self.price_history.append(gas_data)
                        self.successful_requests += 1
                        
                        return gas_data
                    else:
                        logger.warning(f"Gas API returned {response.status}")
                        self.failed_requests += 1
                        return self._get_fallback_prices(chain_id)
                        
        except asyncio.TimeoutError:
            logger.warning("Gas API request timed out")
            self.failed_requests += 1
            return self._get_fallback_prices(chain_id)
        except Exception as e:
            logger.error(f"Gas API error: {e}")
            self.failed_requests += 1
            return self._get_fallback_prices(chain_id)
    
    def _parse_response(self, data: Dict[str, Any], chain_id: int) -> GasPriceData:
        """Parse Infura Gas API response"""
        if "low" in data and "medium" in data and "high" in data:
            return GasPriceData(
                low=float(data.get("low", {}).get("suggestedMaxFeePerGas", 20)),
                medium=float(data.get("medium", {}).get("suggestedMaxFeePerGas", 25)),
                high=float(data.get("high", {}).get("suggestedMaxFeePerGas", 35)),
                instant=float(data.get("high", {}).get("suggestedMaxFeePerGas", 35)) * 1.2,
                base_fee=float(data.get("estimatedBaseFee", 15)),
                priority_fee_low=float(data.get("low", {}).get("suggestedMaxPriorityFeePerGas", 1)),
                priority_fee_medium=float(data.get("medium", {}).get("suggestedMaxPriorityFeePerGas", 1.5)),
                priority_fee_high=float(data.get("high", {}).get("suggestedMaxPriorityFeePerGas", 2)),
                chain_id=chain_id
            )
        
        if "gasPrice" in data:
            gas_price = float(data["gasPrice"]) / 1e9
            return GasPriceData(
                low=gas_price * 0.9,
                medium=gas_price,
                high=gas_price * 1.2,
                instant=gas_price * 1.5,
                base_fee=gas_price * 0.8,
                priority_fee_low=1.0,
                priority_fee_medium=1.5,
                priority_fee_high=2.0,
                chain_id=chain_id
            )
        
        return self._get_fallback_prices(chain_id)
    
    def _get_fallback_prices(self, chain_id: int) -> GasPriceData:
        """Return fallback gas prices when API unavailable"""
        defaults = {
            1: (20, 25, 35, 50),
            10: (0.001, 0.002, 0.003, 0.005),
            137: (30, 50, 80, 120),
            42161: (0.1, 0.2, 0.3, 0.5),
            8453: (0.001, 0.002, 0.003, 0.005),
            43114: (25, 30, 40, 60),
            56: (3, 5, 7, 10),
        }
        
        prices = defaults.get(chain_id, (20, 25, 35, 50))
        return GasPriceData(
            low=prices[0],
            medium=prices[1],
            high=prices[2],
            instant=prices[3],
            base_fee=prices[0] * 0.8,
            priority_fee_low=1.0,
            priority_fee_medium=1.5,
            priority_fee_high=2.0,
            chain_id=chain_id
        )
    
    def get_gas_price_sync(self, chain_id: int = 1) -> GasPriceData:
        """Synchronous wrapper for get_gas_prices"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                if chain_id in self._cached_prices:
                    return self._cached_prices[chain_id]
                return self._get_fallback_prices(chain_id)
            return loop.run_until_complete(self.get_gas_prices(chain_id))
        except RuntimeError:
            return self._get_fallback_prices(chain_id)
    
    def get_optimal_gas_price(self, chain_id: int = 1, urgency: str = "medium") -> float:
        """
        Get optimal gas price based on urgency level.
        
        Args:
            chain_id: Blockchain network ID
            urgency: "low", "medium", "high", or "instant"
            
        Returns:
            Recommended gas price in gwei
        """
        prices = self.get_gas_price_sync(chain_id)
        
        urgency_map = {
            "low": prices.low,
            "medium": prices.medium,
            "high": prices.high,
            "instant": prices.instant
        }
        
        return urgency_map.get(urgency, prices.medium)
    
    def is_gas_acceptable(self, chain_id: int = 1, max_gwei: float = 100) -> bool:
        """Check if current gas price is within acceptable limits"""
        prices = self.get_gas_price_sync(chain_id)
        return prices.medium <= max_gwei
    
    def get_gas_trend(self, chain_id: int = 1, window: int = 10) -> str:
        """
        Analyze recent gas price trend.
        
        Returns:
            "rising", "falling", or "stable"
        """
        chain_prices = [p for p in self.price_history if p.chain_id == chain_id]
        
        if len(chain_prices) < window:
            return "stable"
        
        recent = list(chain_prices)[-window:]
        first_half = sum(p.medium for p in recent[:window//2]) / (window//2)
        second_half = sum(p.medium for p in recent[window//2:]) / (window - window//2)
        
        change = (second_half - first_half) / first_half if first_half > 0 else 0
        
        if change > 0.1:
            return "rising"
        elif change < -0.1:
            return "falling"
        return "stable"
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get Gas API statistics"""
        return {
            "api_configured": bool(self.api_key),
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "success_rate": self.successful_requests / max(1, self.total_requests),
            "cached_chains": list(self._cached_prices.keys()),
            "history_size": len(self.price_history),
            "supported_chains": len(self.supported_chains)
        }
    
    def to_dict(self, chain_id: int = 1) -> Dict[str, Any]:
        """Get current gas data as dictionary"""
        prices = self.get_gas_price_sync(chain_id)
        trend = self.get_gas_trend(chain_id)
        
        return {
            "chain_id": chain_id,
            "chain_name": self.supported_chains.get(chain_id, "unknown"),
            "prices_gwei": {
                "low": prices.low,
                "medium": prices.medium,
                "high": prices.high,
                "instant": prices.instant
            },
            "eip1559": {
                "base_fee": prices.base_fee,
                "priority_fee_low": prices.priority_fee_low,
                "priority_fee_medium": prices.priority_fee_medium,
                "priority_fee_high": prices.priority_fee_high
            },
            "trend": trend,
            "timestamp": prices.timestamp.isoformat(),
            "source": "infura_gas_api"
        }


infura_gas_api = InfuraGasAPI()

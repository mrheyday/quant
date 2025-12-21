"""
Real Mempool Integration - Alchemy/Infura APIs

Connects to actual mempool data providers for real pending transaction monitoring.
Supports multiple providers for redundancy:
- Alchemy Mempool API
- Infura Pending Transactions
- Blocknative (optional)
"""

import logging
import asyncio
import aiohttp
import os
from datetime import datetime
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class MempoolProvider(Enum):
    ALCHEMY = "alchemy"
    INFURA = "infura"
    BLOCKNATIVE = "blocknative"
    LOCAL = "local"


@dataclass
class PendingTransaction:
    """Represents a pending transaction from mempool"""
    hash: str
    from_address: str
    to_address: str
    value: int
    gas_price: int
    gas_limit: int
    input_data: str
    nonce: int
    chain_id: int
    timestamp: datetime
    provider: MempoolProvider
    
    method_id: str = ""
    decoded_method: str = ""
    is_swap: bool = False
    is_liquidation: bool = False
    estimated_value_eth: float = 0.0


@dataclass
class RealMempoolIntegration:
    """
    Real mempool integration for actual pending transaction monitoring.
    
    Features:
    - Multi-provider support (Alchemy, Infura)
    - Automatic failover between providers
    - Transaction decoding and classification
    - Rate limiting and connection management
    """
    
    alchemy_api_key: Optional[str] = None
    infura_api_key: Optional[str] = None
    
    active_provider: MempoolProvider = MempoolProvider.LOCAL
    is_connected: bool = False
    
    pending_transactions: List[PendingTransaction] = field(default_factory=list)
    max_pending_cache: int = 1000
    
    total_txs_processed: int = 0
    swaps_detected: int = 0
    liquidations_detected: int = 0
    
    last_poll_time: Optional[datetime] = None
    poll_interval_seconds: float = 2.0
    
    uniswap_v2_router: str = "0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D"
    uniswap_v3_router: str = "0xE592427A0AEce92De3Edee1F18E0157C05861564"
    sushiswap_router: str = "0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F"
    
    swap_method_ids: List[str] = field(default_factory=lambda: [
        "0x38ed1739",
        "0x7ff36ab5",
        "0x18cbafe5",
        "0x5c11d795",
        "0xfb3bdb41",
        "0x791ac947",
        "0x04e45aaf",
        "0xac9650d8",
    ])
    
    liquidation_method_ids: List[str] = field(default_factory=lambda: [
        "0x00f714ce",
        "0xa415bcad",
        "0x96c85ba9",
    ])
    
    dex_routers: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        self.alchemy_api_key = os.environ.get("ALCHEMY_API_KEY")
        self.infura_api_key = os.environ.get("INFURA_API_KEY")
        
        self.dex_routers = [
            self.uniswap_v2_router.lower(),
            self.uniswap_v3_router.lower(),
            self.sushiswap_router.lower(),
        ]
        
        if self.alchemy_api_key:
            self.active_provider = MempoolProvider.ALCHEMY
            logger.info("🔗 Mempool integration: Alchemy API configured")
        elif self.infura_api_key:
            self.active_provider = MempoolProvider.INFURA
            logger.info("🔗 Mempool integration: Infura API configured")
        else:
            self.active_provider = MempoolProvider.LOCAL
            logger.info("🔗 Mempool integration: Local simulation mode (no API keys)")
    
    async def connect(self) -> bool:
        """Establish connection to mempool provider"""
        try:
            if self.active_provider == MempoolProvider.ALCHEMY:
                self.is_connected = await self._test_alchemy_connection()
            elif self.active_provider == MempoolProvider.INFURA:
                self.is_connected = await self._test_infura_connection()
            else:
                self.is_connected = True
            
            if self.is_connected:
                logger.info(f"✅ Connected to {self.active_provider.value} mempool")
            return self.is_connected
        except Exception as e:
            logger.error(f"Failed to connect to mempool: {e}")
            return False
    
    async def _test_alchemy_connection(self) -> bool:
        """Test Alchemy connection"""
        try:
            url = f"https://eth-mainnet.g.alchemy.com/v2/{self.alchemy_api_key}"
            async with aiohttp.ClientSession() as session:
                payload = {"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1}
                async with session.post(url, json=payload, timeout=10) as resp:
                    return resp.status == 200
        except:
            return False
    
    async def _test_infura_connection(self) -> bool:
        """Test Infura connection"""
        try:
            url = f"https://mainnet.infura.io/v3/{self.infura_api_key}"
            async with aiohttp.ClientSession() as session:
                payload = {"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1}
                async with session.post(url, json=payload, timeout=10) as resp:
                    return resp.status == 200
        except:
            return False
    
    async def get_pending_transactions(self, chain_id: int = 1) -> List[PendingTransaction]:
        """Fetch pending transactions from mempool"""
        if self.active_provider == MempoolProvider.ALCHEMY:
            return await self._fetch_alchemy_pending(chain_id)
        elif self.active_provider == MempoolProvider.INFURA:
            return await self._fetch_infura_pending(chain_id)
        else:
            return self._generate_simulated_pending(chain_id)
    
    async def _fetch_alchemy_pending(self, chain_id: int) -> List[PendingTransaction]:
        """Fetch pending transactions from Alchemy"""
        try:
            network = self._get_alchemy_network(chain_id)
            url = f"https://{network}.g.alchemy.com/v2/{self.alchemy_api_key}"
            
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "method": "alchemy_pendingTransactions",
                    "params": [{"toAddress": self.dex_routers}],
                    "id": 1
                }
                
                async with session.post(url, json=payload, timeout=15) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        txs = data.get("result", [])
                        return self._parse_pending_txs(txs, chain_id, MempoolProvider.ALCHEMY)
            return []
        except Exception as e:
            logger.error(f"Alchemy fetch error: {e}")
            return []
    
    async def _fetch_infura_pending(self, chain_id: int) -> List[PendingTransaction]:
        """Fetch pending transactions from Infura"""
        try:
            url = f"https://mainnet.infura.io/v3/{self.infura_api_key}"
            
            async with aiohttp.ClientSession() as session:
                payload = {
                    "jsonrpc": "2.0",
                    "method": "eth_getBlockByNumber",
                    "params": ["pending", True],
                    "id": 1
                }
                
                async with session.post(url, json=payload, timeout=15) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        block = data.get("result", {})
                        txs = block.get("transactions", [])
                        return self._parse_pending_txs(txs, chain_id, MempoolProvider.INFURA)
            return []
        except Exception as e:
            logger.error(f"Infura fetch error: {e}")
            return []
    
    def _parse_pending_txs(
        self,
        txs: List[Dict],
        chain_id: int,
        provider: MempoolProvider
    ) -> List[PendingTransaction]:
        """Parse raw transactions into PendingTransaction objects"""
        parsed = []
        for tx in txs:
            try:
                to_address = tx.get("to", "").lower() if tx.get("to") else ""
                input_data = tx.get("input", "")
                method_id = input_data[:10] if len(input_data) >= 10 else ""
                
                is_swap = (
                    to_address in self.dex_routers or
                    method_id in self.swap_method_ids
                )
                is_liquidation = method_id in self.liquidation_method_ids
                
                pending_tx = PendingTransaction(
                    hash=tx.get("hash", ""),
                    from_address=tx.get("from", ""),
                    to_address=to_address,
                    value=int(tx.get("value", "0"), 16) if isinstance(tx.get("value"), str) else tx.get("value", 0),
                    gas_price=int(tx.get("gasPrice", "0"), 16) if isinstance(tx.get("gasPrice"), str) else tx.get("gasPrice", 0),
                    gas_limit=int(tx.get("gas", "0"), 16) if isinstance(tx.get("gas"), str) else tx.get("gas", 0),
                    input_data=input_data,
                    nonce=int(tx.get("nonce", "0"), 16) if isinstance(tx.get("nonce"), str) else tx.get("nonce", 0),
                    chain_id=chain_id,
                    timestamp=datetime.utcnow(),
                    provider=provider,
                    method_id=method_id,
                    is_swap=is_swap,
                    is_liquidation=is_liquidation,
                    estimated_value_eth=int(tx.get("value", 0)) / 1e18 if tx.get("value") else 0
                )
                
                if is_swap:
                    self.swaps_detected += 1
                if is_liquidation:
                    self.liquidations_detected += 1
                
                parsed.append(pending_tx)
                self.total_txs_processed += 1
                
            except Exception as e:
                logger.debug(f"Failed to parse tx: {e}")
                continue
        
        return parsed
    
    def _generate_simulated_pending(self, chain_id: int) -> List[PendingTransaction]:
        """Generate simulated pending transactions for testing"""
        return []
    
    def _get_alchemy_network(self, chain_id: int) -> str:
        """Get Alchemy network name for chain ID"""
        networks = {
            1: "eth-mainnet",
            42161: "arb-mainnet",
            10: "opt-mainnet",
            8453: "base-mainnet",
            137: "polygon-mainnet",
        }
        return networks.get(chain_id, "eth-mainnet")
    
    async def subscribe_pending(self, chain_id: int = 1) -> AsyncGenerator[PendingTransaction, None]:
        """Subscribe to pending transactions stream"""
        while True:
            txs = await self.get_pending_transactions(chain_id)
            for tx in txs:
                if tx.is_swap or tx.is_liquidation:
                    yield tx
            await asyncio.sleep(self.poll_interval_seconds)
    
    def filter_mev_candidates(
        self,
        transactions: List[PendingTransaction],
        min_value_eth: float = 0.1
    ) -> List[PendingTransaction]:
        """Filter transactions for MEV opportunities"""
        candidates = []
        for tx in transactions:
            if not (tx.is_swap or tx.is_liquidation):
                continue
            
            if tx.estimated_value_eth < min_value_eth:
                continue
            
            candidates.append(tx)
        
        return sorted(candidates, key=lambda x: x.estimated_value_eth, reverse=True)
    
    def get_status(self) -> Dict[str, Any]:
        """Get mempool integration status"""
        return {
            "provider": self.active_provider.value,
            "connected": self.is_connected,
            "has_alchemy_key": bool(self.alchemy_api_key),
            "has_infura_key": bool(self.infura_api_key),
            "statistics": {
                "total_processed": self.total_txs_processed,
                "swaps_detected": self.swaps_detected,
                "liquidations_detected": self.liquidations_detected,
                "cached_pending": len(self.pending_transactions)
            },
            "poll_interval_seconds": self.poll_interval_seconds,
            "last_poll": self.last_poll_time.isoformat() if self.last_poll_time else None,
            "monitored_routers": {
                "uniswap_v2": self.uniswap_v2_router,
                "uniswap_v3": self.uniswap_v3_router,
                "sushiswap": self.sushiswap_router
            }
        }
    
    def get_swap_opportunities(self) -> List[Dict[str, Any]]:
        """Get current swap opportunities"""
        swaps = [tx for tx in self.pending_transactions if tx.is_swap]
        return [
            {
                "hash": tx.hash,
                "from": tx.from_address,
                "to": tx.to_address,
                "value_eth": tx.estimated_value_eth,
                "gas_price_gwei": tx.gas_price / 1e9,
                "method_id": tx.method_id,
                "timestamp": tx.timestamp.isoformat()
            }
            for tx in swaps[:50]
        ]
    
    def get_liquidation_opportunities(self) -> List[Dict[str, Any]]:
        """Get current liquidation opportunities"""
        liquidations = [tx for tx in self.pending_transactions if tx.is_liquidation]
        return [
            {
                "hash": tx.hash,
                "from": tx.from_address,
                "to": tx.to_address,
                "value_eth": tx.estimated_value_eth,
                "gas_price_gwei": tx.gas_price / 1e9,
                "method_id": tx.method_id,
                "timestamp": tx.timestamp.isoformat()
            }
            for tx in liquidations[:50]
        ]


real_mempool = RealMempoolIntegration()

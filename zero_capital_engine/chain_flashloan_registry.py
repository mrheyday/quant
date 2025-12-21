"""
Chain-Aware Flash Loan Registry

Maps flash loan providers to their specific chain deployments with
correct contract addresses. Only chain-relevant providers are returned.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ChainFlashLoanProvider:
    """Flash loan provider configuration for a specific chain"""
    provider_name: str
    chain_id: int
    chain_name: str
    pool_address: str
    fee_bps: int
    supported_assets: List[str]
    max_liquidity_usd: float = 0
    enabled: bool = True
    notes: str = ""


CHAIN_FLASH_LOAN_REGISTRY: Dict[int, List[ChainFlashLoanProvider]] = {
    1: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "LINK", "AAVE", "wstETH", "cbETH", "rETH"],
            max_liquidity_usd=10_000_000_000,
            notes="Primary Aave V3 pool"
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "BAL", "wstETH"],
            max_liquidity_usd=2_000_000_000,
            notes="Zero fee flash loans"
        ),
        ChainFlashLoanProvider(
            provider_name="dydx",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0x1E0447b19BB6EcFdAe1e4AE1694b0C3659614e4e",
            fee_bps=0,
            supported_assets=["WETH", "DAI", "USDC"],
            max_liquidity_usd=500_000_000,
            notes="Solo Margin flash loans"
        ),
        ChainFlashLoanProvider(
            provider_name="maker",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0x60744434d6339a6B27d73d9Eda62b6F66a0a04FA",
            fee_bps=0,
            supported_assets=["DAI"],
            max_liquidity_usd=5_000_000_000,
            notes="DAI flash mints - massive liquidity"
        ),
        ChainFlashLoanProvider(
            provider_name="spark",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0xC13e21B648A5Ee794902342038FF3aDAB66BE987",
            fee_bps=0,
            supported_assets=["DAI", "USDC", "USDT", "WETH", "wstETH", "rETH", "sDAI"],
            max_liquidity_usd=3_000_000_000,
            notes="MakerDAO-backed, zero fee"
        ),
        ChainFlashLoanProvider(
            provider_name="morpho",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "wstETH", "cbETH", "sDAI"],
            max_liquidity_usd=1_500_000_000,
            notes="Morpho Blue - optimized rates"
        ),
        ChainFlashLoanProvider(
            provider_name="compound_v3",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0xc3d688B66703497DAA19211EEdff47f25384cdc3",
            fee_bps=0,
            supported_assets=["USDC", "WETH"],
            max_liquidity_usd=2_000_000_000,
            notes="Comet USDC/WETH markets"
        ),
        ChainFlashLoanProvider(
            provider_name="euler",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0x29a56a1b8214D9Cf7c5561811750C5F6Db98a5FF",
            fee_bps=9,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "LINK", "UNI", "AAVE"],
            max_liquidity_usd=500_000_000,
            notes="Euler V2 modular vaults"
        ),
        ChainFlashLoanProvider(
            provider_name="radiant",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            pool_address="0xA950974f64aA33f27F6C5e017eEE93BF7588ED07",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "WBTC", "DAI", "wstETH"],
            max_liquidity_usd=100_000_000,
            notes="Radiant V2 Ethereum"
        ),
    ],
    42161: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=42161,
            chain_name="Arbitrum One",
            pool_address="0x794a61358D6845594F94dc1DB02A252b5b4814aD",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "LINK", "ARB", "wstETH", "rETH"],
            max_liquidity_usd=1_500_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=42161,
            chain_name="Arbitrum One",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "BAL", "ARB"],
            max_liquidity_usd=300_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="radiant",
            chain_id=42161,
            chain_name="Arbitrum One",
            pool_address="0xF4B1486DD74D07706052A33d31d7c0AAFD0659E1",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "WBTC", "ARB", "DAI", "wstETH"],
            max_liquidity_usd=200_000_000,
            notes="Primary Radiant market"
        ),
        ChainFlashLoanProvider(
            provider_name="compound_v3",
            chain_id=42161,
            chain_name="Arbitrum One",
            pool_address="0xA5EDBDD9646f8dFF606d7448e414884C7d905dCA",
            fee_bps=0,
            supported_assets=["USDC", "WETH"],
            max_liquidity_usd=500_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="euler",
            chain_id=42161,
            chain_name="Arbitrum One",
            pool_address="0x29a56a1b8214D9Cf7c5561811750C5F6Db98a5FF",
            fee_bps=9,
            supported_assets=["WETH", "USDC", "USDT", "ARB", "GMX"],
            max_liquidity_usd=100_000_000,
        ),
    ],
    8453: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=8453,
            chain_name="Base",
            pool_address="0xA238Dd80C259a72e81d7e4664a9801593F98d1c5",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDbC", "cbETH", "wstETH"],
            max_liquidity_usd=500_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=8453,
            chain_name="Base",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "cbETH"],
            max_liquidity_usd=100_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="morpho",
            chain_id=8453,
            chain_name="Base",
            pool_address="0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "cbETH", "USDbC"],
            max_liquidity_usd=200_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="compound_v3",
            chain_id=8453,
            chain_name="Base",
            pool_address="0xb125E6687d4313864e53df431d5425969c15Eb2F",
            fee_bps=0,
            supported_assets=["USDC", "WETH", "USDbC"],
            max_liquidity_usd=300_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="euler",
            chain_id=8453,
            chain_name="Base",
            pool_address="0x29a56a1b8214D9Cf7c5561811750C5F6Db98a5FF",
            fee_bps=9,
            supported_assets=["WETH", "USDC", "cbETH"],
            max_liquidity_usd=50_000_000,
        ),
    ],
    10: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=10,
            chain_name="Optimism",
            pool_address="0x794a61358D6845594F94dc1DB02A252b5b4814aD",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "OP", "wstETH", "rETH"],
            max_liquidity_usd=400_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=10,
            chain_name="Optimism",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "OP"],
            max_liquidity_usd=100_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="compound_v3",
            chain_id=10,
            chain_name="Optimism",
            pool_address="0x2e44e174f7D53F0212823acC11C01A11d58c5bCB",
            fee_bps=0,
            supported_assets=["USDC", "WETH"],
            max_liquidity_usd=200_000_000,
        ),
    ],
    137: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=137,
            chain_name="Polygon",
            pool_address="0x794a61358D6845594F94dc1DB02A252b5b4814aD",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "LINK", "AAVE", "MATIC", "wstETH"],
            max_liquidity_usd=600_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=137,
            chain_name="Polygon",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "BAL", "MATIC"],
            max_liquidity_usd=200_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="compound_v3",
            chain_id=137,
            chain_name="Polygon",
            pool_address="0xF25212E676D1F7F89Cd72fFEe66158f541246445",
            fee_bps=0,
            supported_assets=["USDC"],
            max_liquidity_usd=100_000_000,
        ),
    ],
    43114: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=43114,
            chain_name="Avalanche",
            pool_address="0x794a61358D6845594F94dc1DB02A252b5b4814aD",
            fee_bps=5,
            supported_assets=["WAVAX", "USDC", "USDT", "DAI", "WETH", "WBTC", "LINK", "AAVE"],
            max_liquidity_usd=300_000_000,
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=43114,
            chain_name="Avalanche",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WAVAX", "USDC", "USDT", "WETH"],
            max_liquidity_usd=50_000_000,
        ),
    ],
    56: [
        ChainFlashLoanProvider(
            provider_name="radiant",
            chain_id=56,
            chain_name="BNB Chain",
            pool_address="0xd50Cf00b6e600Dd036Ba8eF475677d816d6c4281",
            fee_bps=5,
            supported_assets=["WBNB", "USDC", "USDT", "BTCB", "ETH"],
            max_liquidity_usd=150_000_000,
            notes="Radiant V2 BSC"
        ),
    ],
    100: [
        ChainFlashLoanProvider(
            provider_name="spark",
            chain_id=100,
            chain_name="Gnosis Chain",
            pool_address="0x2Dae5307c5E3FD1CF5A72Cb6F698f915860607e0",
            fee_bps=0,
            supported_assets=["DAI", "USDC", "WETH", "wstETH", "GNO", "sDAI"],
            max_liquidity_usd=200_000_000,
            notes="Spark on Gnosis"
        ),
        ChainFlashLoanProvider(
            provider_name="balancer",
            chain_id=100,
            chain_name="Gnosis Chain",
            pool_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            fee_bps=0,
            supported_assets=["WETH", "USDC", "DAI", "GNO"],
            max_liquidity_usd=50_000_000,
        ),
    ],
    534352: [
        ChainFlashLoanProvider(
            provider_name="aave_v3",
            chain_id=534352,
            chain_name="Scroll",
            pool_address="0x11fCfe756c05AD438e312a7fd934381537D3cFfe",
            fee_bps=5,
            supported_assets=["WETH", "USDC", "USDT", "wstETH"],
            max_liquidity_usd=100_000_000,
        ),
    ],
}


class ChainFlashLoanRegistry:
    """
    Chain-aware flash loan provider registry.
    Returns only providers available on the specified chain.
    """
    
    def __init__(self):
        self.registry = CHAIN_FLASH_LOAN_REGISTRY
        logger.info(f"Chain Flash Loan Registry initialized with {len(self.registry)} chains")
    
    def get_providers_for_chain(self, chain_id: int) -> List[ChainFlashLoanProvider]:
        """Get all flash loan providers available on a specific chain"""
        providers = self.registry.get(chain_id, [])
        return [p for p in providers if p.enabled]
    
    def get_zero_fee_providers(self, chain_id: int) -> List[ChainFlashLoanProvider]:
        """Get zero-fee flash loan providers for a chain"""
        providers = self.get_providers_for_chain(chain_id)
        return [p for p in providers if p.fee_bps == 0]
    
    def get_provider_by_name(self, chain_id: int, provider_name: str) -> Optional[ChainFlashLoanProvider]:
        """Get specific provider on a chain"""
        providers = self.get_providers_for_chain(chain_id)
        for p in providers:
            if p.provider_name == provider_name:
                return p
        return None
    
    def get_best_provider_for_asset(self, chain_id: int, asset: str) -> Optional[ChainFlashLoanProvider]:
        """Get best (lowest fee) provider for an asset on a chain"""
        providers = self.get_providers_for_chain(chain_id)
        matching = [p for p in providers if asset.upper() in [a.upper() for a in p.supported_assets]]
        if not matching:
            return None
        return min(matching, key=lambda p: p.fee_bps)
    
    def get_providers_for_asset(self, chain_id: int, asset: str) -> List[ChainFlashLoanProvider]:
        """Get all providers that support an asset on a chain"""
        providers = self.get_providers_for_chain(chain_id)
        return [p for p in providers if asset.upper() in [a.upper() for a in p.supported_assets]]
    
    def get_chain_summary(self, chain_id: int) -> Dict[str, Any]:
        """Get summary of flash loan options on a chain"""
        providers = self.get_providers_for_chain(chain_id)
        zero_fee = self.get_zero_fee_providers(chain_id)
        
        all_assets = set()
        for p in providers:
            all_assets.update(p.supported_assets)
        
        total_liquidity = sum(p.max_liquidity_usd for p in providers)
        
        return {
            "chain_id": chain_id,
            "chain_name": providers[0].chain_name if providers else "Unknown",
            "total_providers": len(providers),
            "zero_fee_providers": len(zero_fee),
            "zero_fee_names": [p.provider_name for p in zero_fee],
            "supported_assets": sorted(list(all_assets)),
            "total_liquidity_usd": total_liquidity,
            "providers": [
                {
                    "name": p.provider_name,
                    "fee_bps": p.fee_bps,
                    "fee_percent": f"{p.fee_bps / 100:.2f}%",
                    "pool_address": p.pool_address,
                    "assets": p.supported_assets,
                    "liquidity_usd": p.max_liquidity_usd,
                    "notes": p.notes
                }
                for p in sorted(providers, key=lambda x: x.fee_bps)
            ]
        }
    
    def get_all_supported_chains(self) -> List[int]:
        """Get all chains with flash loan support"""
        return list(self.registry.keys())
    
    def get_global_summary(self) -> Dict[str, Any]:
        """Get global flash loan capability summary"""
        all_providers = set()
        all_assets = set()
        total_liquidity = 0
        
        for chain_id, providers in self.registry.items():
            for p in providers:
                all_providers.add(p.provider_name)
                all_assets.update(p.supported_assets)
                total_liquidity += p.max_liquidity_usd
        
        return {
            "total_chains": len(self.registry),
            "chains": list(self.registry.keys()),
            "unique_providers": sorted(list(all_providers)),
            "provider_count": len(all_providers),
            "unique_assets": sorted(list(all_assets)),
            "asset_count": len(all_assets),
            "total_liquidity_usd": total_liquidity,
            "total_liquidity_formatted": f"${total_liquidity / 1_000_000_000:.1f}B"
        }


chain_flashloan_registry = ChainFlashLoanRegistry()

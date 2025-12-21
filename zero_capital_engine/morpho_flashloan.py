"""
Morpho Flash Loans

Morpho is a lending protocol optimizer that provides flash loans
through its Blue lending markets with minimal fees.

Supported Assets: Multiple ERC20 tokens
Fee: 0% (no flash loan fee)
Networks: Ethereum, Base
"""

import os
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)


@dataclass
class MorphoFlashLoanConfig:
    """Morpho flash loan configuration"""
    chain_id: int = 1
    fee_bps: int = 0


class MorphoFlashLoan:
    """
    Morpho Flash Loan Integration
    
    Features:
    - Zero fee flash loans
    - Optimized lending rates
    - Multiple market support
    - High capital efficiency
    """
    
    PROVIDER_NAME = "morpho"
    SUPPORTED_NETWORKS = {
        1: "Ethereum Mainnet",
        8453: "Base"
    }
    
    ADDRESSES = {
        1: {
            "morpho_blue": "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb",
            "bundler": "0x4095F064B8d3c3548A3bebfd0Bbfd04750E30077",
        },
        8453: {
            "morpho_blue": "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb",
            "bundler": "0x23055618898e202386e6c13955a58D3C68200BFB",
        }
    }
    
    SUPPORTED_ASSETS = {
        1: ["WETH", "USDC", "USDT", "DAI", "WBTC", "wstETH", "cbETH", "sDAI"],
        8453: ["WETH", "USDC", "cbETH", "USDbC"]
    }
    
    def __init__(self, chain_id: int = 1):
        self.chain_id = chain_id
        self.fee_bps = 0
        self.rpc_url = self._get_rpc_url()
        self.w3 = None
        
        if chain_id not in self.SUPPORTED_NETWORKS:
            logger.warning(f"Morpho not supported on chain {chain_id}")
        
        logger.info(f"Morpho Flash Loan initialized on {self.SUPPORTED_NETWORKS.get(chain_id, 'Unknown')}")
    
    def _get_rpc_url(self) -> str:
        """Get RPC URL for chain"""
        infura_key = os.environ.get("INFURA_API_KEY", "")
        chain_slugs = {
            1: "mainnet",
            8453: "base-mainnet"
        }
        slug = chain_slugs.get(self.chain_id, "mainnet")
        return f"https://{slug}.infura.io/v3/{infura_key}"
    
    def connect(self) -> bool:
        """Connect to blockchain"""
        try:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            return self.w3.is_connected()
        except Exception as e:
            logger.error(f"Morpho connection failed: {e}")
            return False
    
    def get_flash_fee(self, amount: int) -> int:
        """Calculate flash loan fee (0% for Morpho)"""
        return 0
    
    def get_supported_assets(self) -> List[str]:
        """Get supported assets for current chain"""
        return self.SUPPORTED_ASSETS.get(self.chain_id, [])
    
    def build_flash_loan_params(
        self,
        receiver: str,
        token: str,
        amount: int,
        callback_data: bytes = b""
    ) -> Dict:
        """Build parameters for flash loan call"""
        return {
            "to": self.ADDRESSES.get(self.chain_id, {}).get("morpho_blue", ""),
            "function": "flashLoan",
            "params": {
                "token": token,
                "assets": amount,
                "data": callback_data
            },
            "provider": self.PROVIDER_NAME,
            "fee": 0,
            "fee_bps": 0
        }
    
    def get_provider_info(self) -> Dict:
        """Get provider information"""
        return {
            "provider": self.PROVIDER_NAME,
            "name": "Morpho Blue",
            "chain_id": self.chain_id,
            "network": self.SUPPORTED_NETWORKS.get(self.chain_id, "Unknown"),
            "supported_assets": self.get_supported_assets(),
            "fee_bps": 0,
            "fee_description": "Zero fee flash loans",
            "capital_efficient": True,
            "contracts": self.ADDRESSES.get(self.chain_id, {})
        }


morpho_flashloan = MorphoFlashLoan()

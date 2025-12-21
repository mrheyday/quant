"""
Spark Protocol Flash Loans

Spark is MakerDAO's lending protocol (fork of Aave V3).
Provides flash loans with Aave-compatible interface.

Supported Assets: Multiple ERC20 tokens
Fee: 0% (subsidized by Maker)
Networks: Ethereum Mainnet, Gnosis
"""

import os
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)


@dataclass
class SparkFlashLoanConfig:
    """Spark flash loan configuration"""
    chain_id: int = 1
    fee_bps: int = 0


class SparkFlashLoan:
    """
    Spark Protocol Flash Loan Integration
    
    Features:
    - Zero fee flash loans (subsidized)
    - Aave V3 compatible interface
    - DAI-focused but multi-asset
    - Backed by MakerDAO
    """
    
    PROVIDER_NAME = "spark"
    SUPPORTED_NETWORKS = {
        1: "Ethereum Mainnet",
        100: "Gnosis Chain"
    }
    
    ADDRESSES = {
        1: {
            "pool": "0xC13e21B648A5Ee794902342038FF3aDAB66BE987",
            "pool_data_provider": "0xFc21d6d146E6086B8359705C8b28512a983db0cb",
        },
        100: {
            "pool": "0x2Dae5307c5E3FD1CF5A72Cb6F698f915860607e0",
            "pool_data_provider": "0x2a002054A06546bB5a264D57A81347e23Af91D18",
        }
    }
    
    SUPPORTED_ASSETS = {
        1: ["DAI", "USDC", "USDT", "WETH", "wstETH", "rETH", "sDAI", "GNO"],
        100: ["DAI", "USDC", "WETH", "wstETH", "GNO", "sDAI"]
    }
    
    def __init__(self, chain_id: int = 1):
        self.chain_id = chain_id
        self.fee_bps = 0
        self.rpc_url = self._get_rpc_url()
        self.w3 = None
        
        if chain_id not in self.SUPPORTED_NETWORKS:
            logger.warning(f"Spark not supported on chain {chain_id}")
        
        logger.info(f"Spark Flash Loan initialized on {self.SUPPORTED_NETWORKS.get(chain_id, 'Unknown')}")
    
    def _get_rpc_url(self) -> str:
        """Get RPC URL for chain"""
        infura_key = os.environ.get("INFURA_API_KEY", "")
        if self.chain_id == 1:
            return f"https://mainnet.infura.io/v3/{infura_key}"
        elif self.chain_id == 100:
            return "https://rpc.gnosischain.com"
        return f"https://mainnet.infura.io/v3/{infura_key}"
    
    def connect(self) -> bool:
        """Connect to blockchain"""
        try:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            return self.w3.is_connected()
        except Exception as e:
            logger.error(f"Spark connection failed: {e}")
            return False
    
    def get_flash_fee(self, amount: int) -> int:
        """Calculate flash loan fee (0% for Spark)"""
        return 0
    
    def get_supported_assets(self) -> List[str]:
        """Get supported assets for current chain"""
        return self.SUPPORTED_ASSETS.get(self.chain_id, [])
    
    def build_flash_loan_params(
        self,
        receiver: str,
        assets: List[str],
        amounts: List[int],
        modes: List[int] = None,
        callback_data: bytes = b""
    ) -> Dict:
        """Build parameters for flash loan call (Aave V3 compatible)"""
        if modes is None:
            modes = [0] * len(assets)
        
        return {
            "to": self.ADDRESSES.get(self.chain_id, {}).get("pool", ""),
            "function": "flashLoan",
            "params": {
                "receiverAddress": receiver,
                "assets": assets,
                "amounts": amounts,
                "interestRateModes": modes,
                "onBehalfOf": receiver,
                "params": callback_data,
                "referralCode": 0
            },
            "provider": self.PROVIDER_NAME,
            "fee": 0,
            "fee_bps": 0
        }
    
    def get_provider_info(self) -> Dict:
        """Get provider information"""
        return {
            "provider": self.PROVIDER_NAME,
            "name": "Spark Protocol",
            "chain_id": self.chain_id,
            "network": self.SUPPORTED_NETWORKS.get(self.chain_id, "Unknown"),
            "supported_assets": self.get_supported_assets(),
            "fee_bps": 0,
            "fee_description": "Zero fee (subsidized by MakerDAO)",
            "aave_compatible": True,
            "contracts": self.ADDRESSES.get(self.chain_id, {})
        }


spark_flashloan = SparkFlashLoan()

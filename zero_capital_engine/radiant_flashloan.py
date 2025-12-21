"""
Radiant Capital Flash Loans

Radiant V2 is an omnichain lending protocol providing flash loans
with cross-chain capabilities via LayerZero.

Supported Assets: Multiple ERC20 tokens
Fee: 0.05% (5 bps)
Networks: Arbitrum, BSC, Ethereum
"""

import os
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)


@dataclass
class RadiantFlashLoanConfig:
    """Radiant flash loan configuration"""
    chain_id: int = 42161
    fee_bps: int = 5


class RadiantFlashLoan:
    """
    Radiant Capital Flash Loan Integration
    
    Features:
    - Low fees (0.05%)
    - Omnichain lending (LayerZero)
    - Aave V2 compatible interface
    - Multi-chain support
    """
    
    PROVIDER_NAME = "radiant"
    SUPPORTED_NETWORKS = {
        42161: "Arbitrum One",
        56: "BNB Chain",
        1: "Ethereum Mainnet"
    }
    
    ADDRESSES = {
        42161: {
            "lending_pool": "0xF4B1486DD74D07706052A33d31d7c0AAFD0659E1",
            "data_provider": "0x596B0cc4c5094507C50b579a662FE7e7b094A2cC",
        },
        56: {
            "lending_pool": "0xd50Cf00b6e600Dd036Ba8eF475677d816d6c4281",
            "data_provider": "0x2f9D57E97C3DFED8676e605BC504a48E0c5917E9",
        },
        1: {
            "lending_pool": "0xA950974f64aA33f27F6C5e017eEE93BF7588ED07",
            "data_provider": "0x362f3BB63Cff83bd169aE1793979E9e537993813",
        }
    }
    
    SUPPORTED_ASSETS = {
        42161: ["WETH", "USDC", "USDT", "WBTC", "ARB", "DAI", "wstETH"],
        56: ["WBNB", "USDC", "USDT", "BTCB", "ETH"],
        1: ["WETH", "USDC", "USDT", "WBTC", "DAI", "wstETH"]
    }
    
    def __init__(self, chain_id: int = 42161):
        self.chain_id = chain_id
        self.fee_bps = 5
        self.rpc_url = self._get_rpc_url()
        self.w3 = None
        
        if chain_id not in self.SUPPORTED_NETWORKS:
            logger.warning(f"Radiant not supported on chain {chain_id}")
        
        logger.info(f"Radiant Flash Loan initialized on {self.SUPPORTED_NETWORKS.get(chain_id, 'Unknown')}")
    
    def _get_rpc_url(self) -> str:
        """Get RPC URL for chain"""
        infura_key = os.environ.get("INFURA_API_KEY", "")
        chain_slugs = {
            1: "mainnet",
            42161: "arbitrum-mainnet",
            56: "bsc-mainnet"
        }
        slug = chain_slugs.get(self.chain_id, "mainnet")
        return f"https://{slug}.infura.io/v3/{infura_key}"
    
    def connect(self) -> bool:
        """Connect to blockchain"""
        try:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            return self.w3.is_connected()
        except Exception as e:
            logger.error(f"Radiant connection failed: {e}")
            return False
    
    def get_flash_fee(self, amount: int) -> int:
        """Calculate flash loan fee (0.05%)"""
        return (amount * self.fee_bps) // 10000
    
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
        """Build parameters for flash loan call (Aave V2 compatible)"""
        if modes is None:
            modes = [0] * len(assets)
        
        return {
            "to": self.ADDRESSES.get(self.chain_id, {}).get("lending_pool", ""),
            "function": "flashLoan",
            "params": {
                "receiverAddress": receiver,
                "assets": assets,
                "amounts": amounts,
                "modes": modes,
                "onBehalfOf": receiver,
                "params": callback_data,
                "referralCode": 0
            },
            "provider": self.PROVIDER_NAME,
            "fee": sum(self.get_flash_fee(a) for a in amounts),
            "fee_bps": self.fee_bps
        }
    
    def get_provider_info(self) -> Dict:
        """Get provider information"""
        return {
            "provider": self.PROVIDER_NAME,
            "name": "Radiant Capital V2",
            "chain_id": self.chain_id,
            "network": self.SUPPORTED_NETWORKS.get(self.chain_id, "Unknown"),
            "supported_assets": self.get_supported_assets(),
            "fee_bps": self.fee_bps,
            "fee_description": "0.05% flash loan fee",
            "omnichain": True,
            "layerzero_enabled": True,
            "contracts": self.ADDRESSES.get(self.chain_id, {})
        }


radiant_flashloan = RadiantFlashLoan()

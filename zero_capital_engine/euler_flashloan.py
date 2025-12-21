"""
Euler Finance Flash Loans

Euler V2 provides flash loans with flexible fee structure.
Supports multiple assets with protocol-level flash loan capabilities.

Supported Assets: Multiple ERC20 tokens
Fee: Variable (typically 0.09%)
Networks: Ethereum, Arbitrum, Base
"""

import os
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)


@dataclass
class EulerFlashLoanConfig:
    """Euler flash loan configuration"""
    chain_id: int = 1
    fee_bps: int = 9


class EulerFlashLoan:
    """
    Euler Finance Flash Loan Integration
    
    Features:
    - Multi-asset support
    - Low fees (0.09%)
    - Modular vault architecture
    - Cross-collateral capabilities
    """
    
    PROVIDER_NAME = "euler"
    SUPPORTED_NETWORKS = {
        1: "Ethereum Mainnet",
        42161: "Arbitrum One",
        8453: "Base"
    }
    
    ADDRESSES = {
        1: {
            "euler_vault_factory": "0x29a56a1b8214D9Cf7c5561811750C5F6Db98a5FF",
            "euler_vault_connector": "0x0C9a3dd6b8F28529d72d7f9CE918D493519EE383",
        },
        42161: {
            "euler_vault_factory": "0x29a56a1b8214D9Cf7c5561811750C5F6Db98a5FF",
            "euler_vault_connector": "0x0C9a3dd6b8F28529d72d7f9CE918D493519EE383",
        },
        8453: {
            "euler_vault_factory": "0x29a56a1b8214D9Cf7c5561811750C5F6Db98a5FF",
            "euler_vault_connector": "0x0C9a3dd6b8F28529d72d7f9CE918D493519EE383",
        }
    }
    
    SUPPORTED_ASSETS = {
        1: ["WETH", "USDC", "USDT", "DAI", "WBTC", "LINK", "UNI", "AAVE"],
        42161: ["WETH", "USDC", "USDT", "ARB", "GMX"],
        8453: ["WETH", "USDC", "cbETH"]
    }
    
    def __init__(self, chain_id: int = 1):
        self.chain_id = chain_id
        self.fee_bps = 9
        self.rpc_url = self._get_rpc_url()
        self.w3 = None
        
        if chain_id not in self.SUPPORTED_NETWORKS:
            logger.warning(f"Euler not supported on chain {chain_id}")
        
        logger.info(f"Euler Flash Loan initialized on {self.SUPPORTED_NETWORKS.get(chain_id, 'Unknown')}")
    
    def _get_rpc_url(self) -> str:
        """Get RPC URL for chain"""
        infura_key = os.environ.get("INFURA_API_KEY", "")
        chain_slugs = {
            1: "mainnet",
            42161: "arbitrum-mainnet",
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
            logger.error(f"Euler connection failed: {e}")
            return False
    
    def get_flash_fee(self, amount: int) -> int:
        """Calculate flash loan fee (0.09%)"""
        return (amount * self.fee_bps) // 10000
    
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
            "to": self.ADDRESSES.get(self.chain_id, {}).get("euler_vault_connector", ""),
            "function": "flashLoan",
            "params": {
                "receiver": receiver,
                "token": token,
                "amount": amount,
                "data": callback_data
            },
            "provider": self.PROVIDER_NAME,
            "fee": self.get_flash_fee(amount),
            "fee_bps": self.fee_bps
        }
    
    def get_provider_info(self) -> Dict:
        """Get provider information"""
        return {
            "provider": self.PROVIDER_NAME,
            "name": "Euler Finance V2",
            "chain_id": self.chain_id,
            "network": self.SUPPORTED_NETWORKS.get(self.chain_id, "Unknown"),
            "supported_assets": self.get_supported_assets(),
            "fee_bps": self.fee_bps,
            "fee_description": "0.09% flash loan fee",
            "modular_vaults": True,
            "contracts": self.ADDRESSES.get(self.chain_id, {})
        }


euler_flashloan = EulerFlashLoan()

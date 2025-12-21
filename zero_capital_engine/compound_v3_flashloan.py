"""
Compound V3 (Comet) Flash Loans

Compound V3 provides flash loans through the Comet protocol
with a simple, efficient interface.

Supported Assets: Base asset per market (USDC, WETH)
Fee: 0% (no flash loan fee)
Networks: Ethereum, Arbitrum, Base, Polygon, Optimism
"""

import os
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)


@dataclass
class CompoundV3FlashLoanConfig:
    """Compound V3 flash loan configuration"""
    chain_id: int = 1
    fee_bps: int = 0


class CompoundV3FlashLoan:
    """
    Compound V3 (Comet) Flash Loan Integration
    
    Features:
    - Zero fee flash loans
    - Simple interface
    - Multiple markets (USDC, WETH)
    - Wide multi-chain support
    """
    
    PROVIDER_NAME = "compound_v3"
    SUPPORTED_NETWORKS = {
        1: "Ethereum Mainnet",
        42161: "Arbitrum One",
        8453: "Base",
        137: "Polygon",
        10: "Optimism"
    }
    
    COMET_ADDRESSES = {
        1: {
            "usdc": "0xc3d688B66703497DAA19211EEdff47f25384cdc3",
            "weth": "0xA17581A9E3356d9A858b789D68B4d866e593aE94",
        },
        42161: {
            "usdc": "0xA5EDBDD9646f8dFF606d7448e414884C7d905dCA",
            "usdc_native": "0x9c4ec768c28520B50860ea7a15bd7213a9fF58bf",
            "weth": "0x6f7D514bbD4aFf3BcD1140B7344b32f063dEe486",
        },
        8453: {
            "usdc": "0xb125E6687d4313864e53df431d5425969c15Eb2F",
            "weth": "0x46e6b214b524310239732D51387075E0e70970bf",
            "usdbc": "0x9c4ec768c28520B50860ea7a15bd7213a9fF58bf",
        },
        137: {
            "usdc": "0xF25212E676D1F7F89Cd72fFEe66158f541246445",
        },
        10: {
            "usdc": "0x2e44e174f7D53F0212823acC11C01A11d58c5bCB",
            "weth": "0xE36A30D249f7761327fd973001A32010b521b6Fd",
        }
    }
    
    SUPPORTED_ASSETS = {
        1: ["USDC", "WETH"],
        42161: ["USDC", "USDC.e", "WETH"],
        8453: ["USDC", "WETH", "USDbC"],
        137: ["USDC"],
        10: ["USDC", "WETH"]
    }
    
    def __init__(self, chain_id: int = 1):
        self.chain_id = chain_id
        self.fee_bps = 0
        self.rpc_url = self._get_rpc_url()
        self.w3 = None
        
        if chain_id not in self.SUPPORTED_NETWORKS:
            logger.warning(f"Compound V3 not supported on chain {chain_id}")
        
        logger.info(f"Compound V3 Flash Loan initialized on {self.SUPPORTED_NETWORKS.get(chain_id, 'Unknown')}")
    
    def _get_rpc_url(self) -> str:
        """Get RPC URL for chain"""
        infura_key = os.environ.get("INFURA_API_KEY", "")
        chain_slugs = {
            1: "mainnet",
            42161: "arbitrum-mainnet",
            8453: "base-mainnet",
            137: "polygon-mainnet",
            10: "optimism-mainnet"
        }
        slug = chain_slugs.get(self.chain_id, "mainnet")
        return f"https://{slug}.infura.io/v3/{infura_key}"
    
    def connect(self) -> bool:
        """Connect to blockchain"""
        try:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            return self.w3.is_connected()
        except Exception as e:
            logger.error(f"Compound V3 connection failed: {e}")
            return False
    
    def get_flash_fee(self, amount: int) -> int:
        """Calculate flash loan fee (0% for Compound V3)"""
        return 0
    
    def get_supported_assets(self) -> List[str]:
        """Get supported assets for current chain"""
        return self.SUPPORTED_ASSETS.get(self.chain_id, [])
    
    def get_comet_address(self, asset: str) -> str:
        """Get Comet contract address for asset"""
        asset_lower = asset.lower()
        chain_comets = self.COMET_ADDRESSES.get(self.chain_id, {})
        return chain_comets.get(asset_lower, "")
    
    def build_flash_loan_params(
        self,
        receiver: str,
        asset: str,
        amount: int,
        callback_data: bytes = b""
    ) -> Dict:
        """Build parameters for flash loan call"""
        comet_address = self.get_comet_address(asset)
        
        return {
            "to": comet_address,
            "function": "withdrawTo",
            "params": {
                "to": receiver,
                "asset": asset,
                "amount": amount,
            },
            "provider": self.PROVIDER_NAME,
            "fee": 0,
            "fee_bps": 0,
            "note": "Compound V3 uses supply/withdraw pattern for flash loans"
        }
    
    def get_provider_info(self) -> Dict:
        """Get provider information"""
        return {
            "provider": self.PROVIDER_NAME,
            "name": "Compound V3 (Comet)",
            "chain_id": self.chain_id,
            "network": self.SUPPORTED_NETWORKS.get(self.chain_id, "Unknown"),
            "supported_assets": self.get_supported_assets(),
            "fee_bps": 0,
            "fee_description": "Zero fee flash loans",
            "markets": self.COMET_ADDRESSES.get(self.chain_id, {}),
            "contracts": self.COMET_ADDRESSES.get(self.chain_id, {})
        }


compound_v3_flashloan = CompoundV3FlashLoan()

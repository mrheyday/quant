"""
Maker DAO Flash Mint - DAI Flash Loans

Maker's DssFlash module allows minting unbacked DAI that must be
repaid within the same transaction. Zero fee flash mints.

Supported Assets: DAI only
Fee: 0% (free)
Max Amount: Debt ceiling (typically billions of DAI)
Networks: Ethereum Mainnet
"""

import os
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)

DSS_FLASH_ABI = [
    {
        "inputs": [
            {"name": "receiver", "type": "address"},
            {"name": "token", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "data", "type": "bytes"}
        ],
        "name": "flashLoan",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "token", "type": "address"}],
        "name": "maxFlashLoan",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "token", "type": "address"}, {"name": "amount", "type": "uint256"}],
        "name": "flashFee",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]


@dataclass
class MakerFlashLoanConfig:
    """Maker flash loan configuration"""
    chain_id: int = 1
    dss_flash_address: str = "0x60744434d6339a6B27d73d9Eda62b6F66a0a04FA"
    dai_address: str = "0x6B175474E89094C44Da98b954EesD5C4124sBeE8"
    fee_bps: int = 0
    max_amount: int = 500_000_000 * 10**18


class MakerFlashLoan:
    """
    Maker DAO Flash Mint Integration
    
    Features:
    - Zero fee flash mints
    - Massive liquidity (billions of DAI)
    - ERC-3156 compliant
    - Single asset (DAI)
    """
    
    PROVIDER_NAME = "maker"
    SUPPORTED_NETWORKS = {1: "Ethereum Mainnet"}
    
    ADDRESSES = {
        1: {
            "dss_flash": "0x60744434d6339a6B27d73d9Eda62b6F66a0a04FA",
            "dai": "0x6B175474E89094C44Da98b954EeD5C4124bBeE8",
        }
    }
    
    def __init__(self, chain_id: int = 1):
        self.chain_id = chain_id
        self.rpc_url = self._get_rpc_url()
        self.w3 = None
        self.dss_flash = None
        self.fee_bps = 0
        
        if chain_id not in self.SUPPORTED_NETWORKS:
            logger.warning(f"Maker flash mint not supported on chain {chain_id}")
        
        logger.info(f"Maker Flash Mint initialized on {self.SUPPORTED_NETWORKS.get(chain_id, 'Unknown')}")
    
    def _get_rpc_url(self) -> str:
        """Get RPC URL for chain"""
        infura_key = os.environ.get("INFURA_API_KEY", "")
        return f"https://mainnet.infura.io/v3/{infura_key}"
    
    def connect(self) -> bool:
        """Connect to blockchain"""
        try:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            if self.w3.is_connected() and self.chain_id in self.ADDRESSES:
                self.dss_flash = self.w3.eth.contract(
                    address=Web3.to_checksum_address(self.ADDRESSES[self.chain_id]["dss_flash"]),
                    abi=DSS_FLASH_ABI
                )
                return True
            return False
        except Exception as e:
            logger.error(f"Maker connection failed: {e}")
            return False
    
    def get_max_flash_loan(self) -> int:
        """Get maximum flash loan amount for DAI"""
        if not self.dss_flash:
            return 500_000_000 * 10**18
        
        try:
            dai_address = self.ADDRESSES[self.chain_id]["dai"]
            return self.dss_flash.functions.maxFlashLoan(
                Web3.to_checksum_address(dai_address)
            ).call()
        except Exception as e:
            logger.error(f"Failed to get max flash loan: {e}")
            return 500_000_000 * 10**18
    
    def get_flash_fee(self, amount: int) -> int:
        """Get flash loan fee (always 0 for Maker)"""
        return 0
    
    def build_flash_loan_params(
        self,
        receiver: str,
        amount: int,
        callback_data: bytes = b""
    ) -> Dict:
        """Build parameters for flash loan call"""
        dai_address = self.ADDRESSES.get(self.chain_id, {}).get("dai", "")
        
        return {
            "to": self.ADDRESSES.get(self.chain_id, {}).get("dss_flash", ""),
            "function": "flashLoan",
            "params": {
                "receiver": receiver,
                "token": dai_address,
                "amount": amount,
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
            "name": "Maker DAO Flash Mint",
            "chain_id": self.chain_id,
            "network": self.SUPPORTED_NETWORKS.get(self.chain_id, "Unknown"),
            "supported_assets": ["DAI"],
            "fee_bps": 0,
            "fee_description": "Zero fee flash mints",
            "max_amount_dai": "500M+ DAI (debt ceiling)",
            "erc3156_compliant": True,
            "contract": self.ADDRESSES.get(self.chain_id, {}).get("dss_flash", "")
        }


maker_flashloan = MakerFlashLoan()

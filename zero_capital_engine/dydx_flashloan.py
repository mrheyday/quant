#!/usr/bin/env python3
"""
dYdX Solo Margin Flash Loan Provider
Integrates with dYdX Solo Margin for flash loans on Ethereum
Fee: 2 wei (essentially free)
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)

DYDX_SOLO_MARGIN = "0x1E0447b19BB6EcFdAe1e4AE1694b0C3659614e4e"
DYDX_PAYABLE_PROXY = "0xa8b39829cE2246f89B31C013b8Cde15506Fb9a76"

DYDX_SUPPORTED_CHAINS = [1]

SUPPORTED_TOKENS: Dict[int, Dict[str, str]] = {
    1: {
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "DAI": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
    },
}

MARKET_IDS = {
    "WETH": 0,
    "DAI": 1,
    "USDC": 2,
}

SOLO_MARGIN_ABI = [
    {
        "constant": False,
        "inputs": [
            {
                "components": [
                    {"name": "owner", "type": "address"},
                    {"name": "number", "type": "uint256"}
                ],
                "name": "accounts",
                "type": "tuple[]"
            },
            {
                "components": [
                    {"name": "actionType", "type": "uint8"},
                    {"name": "accountId", "type": "uint256"},
                    {
                        "components": [
                            {"name": "sign", "type": "bool"},
                            {"name": "denomination", "type": "uint8"},
                            {"name": "ref", "type": "uint8"},
                            {"name": "value", "type": "uint256"}
                        ],
                        "name": "amount",
                        "type": "tuple"
                    },
                    {"name": "primaryMarketId", "type": "uint256"},
                    {"name": "secondaryMarketId", "type": "uint256"},
                    {"name": "otherAddress", "type": "address"},
                    {"name": "otherAccountId", "type": "uint256"},
                    {"name": "data", "type": "bytes"}
                ],
                "name": "actions",
                "type": "tuple[]"
            }
        ],
        "name": "operate",
        "outputs": [],
        "payable": False,
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [{"name": "marketId", "type": "uint256"}],
        "name": "getMarketTokenAddress",
        "outputs": [{"name": "", "type": "address"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    },
]


@dataclass
class DydxFlashLoanQuote:
    """Quote for dYdX flash loan"""
    chain_id: int
    token: str
    token_address: str
    market_id: int
    amount: int
    fee_wei: int
    contract_address: str
    can_execute: bool
    reason: str = ""


class DydxFlashLoanProvider:
    """
    dYdX Solo Margin Flash Loan Provider
    
    Features:
    - 2 wei fee (essentially free)
    - Ethereum mainnet only
    - Supports WETH, DAI, USDC
    - Battle-tested since 2019
    """
    
    FEE_WEI = 2
    
    def __init__(self, rpc_url: Optional[str] = None):
        self.rpc_url = rpc_url or "https://eth.llamarpc.com"
        self.web3: Optional[Web3] = None
        self._init_web3()
    
    def _init_web3(self):
        """Initialize Web3 instance"""
        try:
            self.web3 = Web3(Web3.HTTPProvider(self.rpc_url, request_kwargs={'timeout': 10}))
            if self.web3.is_connected():
                logger.info("dYdX connected to Ethereum mainnet")
        except Exception as e:
            logger.warning(f"Failed to connect to Ethereum: {e}")
    
    def get_contract_address(self) -> str:
        """Get dYdX Solo Margin contract address"""
        return DYDX_SOLO_MARGIN
    
    def is_chain_supported(self, chain_id: int) -> bool:
        """Check if chain is supported (Ethereum only)"""
        return chain_id in DYDX_SUPPORTED_CHAINS
    
    def get_supported_tokens(self, chain_id: int = 1) -> Dict[str, str]:
        """Get supported tokens"""
        return SUPPORTED_TOKENS.get(chain_id, {})
    
    def get_token_address(self, token_symbol: str) -> Optional[str]:
        """Get token address by symbol"""
        return SUPPORTED_TOKENS.get(1, {}).get(token_symbol.upper())
    
    def get_market_id(self, token_symbol: str) -> Optional[int]:
        """Get dYdX market ID for token"""
        return MARKET_IDS.get(token_symbol.upper())
    
    async def get_flash_loan_quote(
        self,
        token_symbol: str,
        amount: int
    ) -> DydxFlashLoanQuote:
        """Get flash loan quote"""
        token_address = self.get_token_address(token_symbol)
        market_id = self.get_market_id(token_symbol)
        
        if not token_address or market_id is None:
            return DydxFlashLoanQuote(
                chain_id=1,
                token=token_symbol,
                token_address="",
                market_id=-1,
                amount=amount,
                fee_wei=self.FEE_WEI,
                contract_address=DYDX_SOLO_MARGIN,
                can_execute=False,
                reason=f"Token {token_symbol} not supported"
            )
        
        return DydxFlashLoanQuote(
            chain_id=1,
            token=token_symbol,
            token_address=token_address,
            market_id=market_id,
            amount=amount,
            fee_wei=self.FEE_WEI,
            contract_address=DYDX_SOLO_MARGIN,
            can_execute=True,
            reason=""
        )
    
    def get_provider_info(self) -> Dict[str, Any]:
        """Get provider information"""
        return {
            "name": "dYdX Solo Margin",
            "fee_wei": self.FEE_WEI,
            "fee_percent": "~0%",
            "supported_chains": DYDX_SUPPORTED_CHAINS,
            "features": [
                "2 wei fee (essentially free)",
                "Ethereum mainnet only",
                "WETH, DAI, USDC support",
                "Battle-tested since 2019"
            ],
            "contract_address": DYDX_SOLO_MARGIN,
            "payable_proxy": DYDX_PAYABLE_PROXY,
            "market_ids": MARKET_IDS,
            "connected": self.web3.is_connected() if self.web3 else False
        }


dydx_provider = DydxFlashLoanProvider()

#!/usr/bin/env python3
"""
Balancer V2 Flash Loan Provider
Integrates with Balancer V2 Vault for flash loans across multiple chains
Fee: 0% (zero fee flash loans)
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from web3 import Web3

logger = logging.getLogger(__name__)

BALANCER_VAULT_ADDRESS = "0xBA12222222228d8Ba445958a75a0704d566BF2C8"

BALANCER_SUPPORTED_CHAINS = [1, 42161, 8453, 10, 137, 43114, 100]

SUPPORTED_TOKENS: Dict[int, Dict[str, str]] = {
    42161: {
        "WETH": "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
        "USDC": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
        "USDT": "0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9",
        "DAI": "0xDA10009cBd5D07dd0CeCc66161FC93D7c9000da1",
        "WBTC": "0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f",
        "BAL": "0x040d1EdC9569d4Bab2D15287Dc5A4F10F56a56B8",
    },
    8453: {
        "WETH": "0x4200000000000000000000000000000000000006",
        "USDbC": "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA",
        "USDC": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "cbETH": "0x2Ae3F1Ec7F1F5012CFEab0185bfc7aa3cf0DEc22",
    },
    1: {
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "DAI": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
        "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
        "BAL": "0xba100000625a3754423978a60c9317c58a424e3D",
    },
}

VAULT_ABI = [
    {
        "inputs": [
            {"internalType": "contract IFlashLoanRecipient", "name": "recipient", "type": "address"},
            {"internalType": "contract IERC20[]", "name": "tokens", "type": "address[]"},
            {"internalType": "uint256[]", "name": "amounts", "type": "uint256[]"},
            {"internalType": "bytes", "name": "userData", "type": "bytes"}
        ],
        "name": "flashLoan",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "contract IERC20", "name": "token", "type": "address"}
        ],
        "name": "getProtocolFeesCollector",
        "outputs": [{"internalType": "contract IProtocolFeesCollector", "name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
]


@dataclass
class BalancerFlashLoanQuote:
    """Quote for Balancer flash loan"""
    chain_id: int
    token: str
    token_address: str
    amount: int
    fee_bps: int
    fee_amount: int
    vault_address: str
    can_execute: bool
    reason: str = ""


class BalancerFlashLoanProvider:
    """
    Balancer V2 Flash Loan Provider
    
    Features:
    - 0% fee (currently free)
    - Multi-token flash loans in single transaction
    - Same vault address on all chains
    - High liquidity from all Balancer pools
    """
    
    FEE_BPS = 0
    
    def __init__(self, rpc_urls: Optional[Dict[int, str]] = None):
        self.rpc_urls = rpc_urls or {
            1: "https://eth.llamarpc.com",
            42161: "https://arb1.arbitrum.io/rpc",
            8453: "https://mainnet.base.org",
            10: "https://mainnet.optimism.io",
            137: "https://polygon-rpc.com",
        }
        self.web3_instances: Dict[int, Web3] = {}
        self._init_web3()
    
    def _init_web3(self):
        """Initialize Web3 instances for each chain"""
        for chain_id, rpc_url in self.rpc_urls.items():
            try:
                w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={'timeout': 10}))
                if w3.is_connected():
                    self.web3_instances[chain_id] = w3
                    logger.info(f"Balancer connected to chain {chain_id}")
            except Exception as e:
                logger.warning(f"Failed to connect to chain {chain_id}: {e}")
    
    def get_vault_address(self, chain_id: int) -> Optional[str]:
        """Get Balancer Vault address (same on all chains)"""
        if chain_id in BALANCER_SUPPORTED_CHAINS:
            return BALANCER_VAULT_ADDRESS
        return None
    
    def is_chain_supported(self, chain_id: int) -> bool:
        """Check if chain is supported"""
        return chain_id in BALANCER_SUPPORTED_CHAINS
    
    def get_supported_tokens(self, chain_id: int) -> Dict[str, str]:
        """Get supported tokens for chain"""
        return SUPPORTED_TOKENS.get(chain_id, {})
    
    def get_token_address(self, chain_id: int, token_symbol: str) -> Optional[str]:
        """Get token address by symbol"""
        tokens = SUPPORTED_TOKENS.get(chain_id, {})
        return tokens.get(token_symbol.upper())
    
    async def get_flash_loan_quote(
        self,
        chain_id: int,
        token_symbol: str,
        amount: int
    ) -> BalancerFlashLoanQuote:
        """Get flash loan quote with fee calculation (always 0)"""
        vault_address = self.get_vault_address(chain_id)
        if not vault_address:
            return BalancerFlashLoanQuote(
                chain_id=chain_id,
                token=token_symbol,
                token_address="",
                amount=amount,
                fee_bps=self.FEE_BPS,
                fee_amount=0,
                vault_address="",
                can_execute=False,
                reason=f"Chain {chain_id} not supported"
            )
        
        token_address = self.get_token_address(chain_id, token_symbol)
        if not token_address:
            return BalancerFlashLoanQuote(
                chain_id=chain_id,
                token=token_symbol,
                token_address="",
                amount=amount,
                fee_bps=self.FEE_BPS,
                fee_amount=0,
                vault_address=vault_address,
                can_execute=False,
                reason=f"Token {token_symbol} not supported on chain {chain_id}"
            )
        
        return BalancerFlashLoanQuote(
            chain_id=chain_id,
            token=token_symbol,
            token_address=token_address,
            amount=amount,
            fee_bps=self.FEE_BPS,
            fee_amount=0,
            vault_address=vault_address,
            can_execute=True,
            reason=""
        )
    
    def encode_flash_loan_call(
        self,
        chain_id: int,
        receiver: str,
        tokens: List[str],
        amounts: List[int],
        user_data: bytes = b""
    ) -> Optional[Dict[str, Any]]:
        """Encode flash loan function call for transaction"""
        vault_address = self.get_vault_address(chain_id)
        if not vault_address:
            return None
        
        w3 = self.web3_instances.get(chain_id)
        if not w3:
            w3 = Web3()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(vault_address),
            abi=VAULT_ABI
        )
        
        checksum_tokens = [Web3.to_checksum_address(t) for t in tokens]
        checksum_receiver = Web3.to_checksum_address(receiver)
        
        data = contract.encodeABI(
            fn_name="flashLoan",
            args=[
                checksum_receiver,
                checksum_tokens,
                amounts,
                user_data
            ]
        )
        
        return {
            "to": vault_address,
            "data": data,
            "value": 0,
            "chain_id": chain_id
        }
    
    def get_provider_info(self) -> Dict[str, Any]:
        """Get provider information"""
        return {
            "name": "Balancer V2",
            "fee_bps": self.FEE_BPS,
            "fee_percent": "0%",
            "supported_chains": BALANCER_SUPPORTED_CHAINS,
            "features": [
                "Zero fee flash loans",
                "Multi-token flash loans",
                "Same vault address on all chains",
                "High liquidity from all pools"
            ],
            "vault_address": BALANCER_VAULT_ADDRESS,
            "connected_chains": list(self.web3_instances.keys())
        }


balancer_provider = BalancerFlashLoanProvider()

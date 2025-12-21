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
        "ARB": "0x912CE59144191C1204E64559FE8253a0e49E6548",
        "GMX": "0xfc5A1A6EB076a2C7aD06eD22C90d7E710E35ad0a",
        "RDNT": "0x3082CC23568eA640225c2467653dB90e9250AaA0",
        "MAGIC": "0x539bdE0d7Dbd336b79148AA742883198BBF60342",
        "wstETH": "0x5979D7b546E38E414F7E9822514be443A4800529",
        "rETH": "0xEC70Dcb4A1EFa46b8F2D97C310C9c4790ba5ffA8",
    },
    8453: {
        "WETH": "0x4200000000000000000000000000000000000006",
        "USDbC": "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA",
        "USDC": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "cbETH": "0x2Ae3F1Ec7F1F5012CFEab0185bfc7aa3cf0DEc22",
        "wstETH": "0xc1CBa3fCea344f92D9239c08C0568f6F2F0ee452",
        "DAI": "0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb",
        "AERO": "0x940181a94A35A4569E4529A3CDfB74e38FD98631",
    },
    1: {
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "DAI": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
        "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
        "BAL": "0xba100000625a3754423978a60c9317c58a424e3D",
        "AAVE": "0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
        "LDO": "0x5A98FcBEA516Cf06857215779Fd812CA3beF1B32",
        "wstETH": "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0",
        "rETH": "0xae78736Cd615f374D3085123A210448E74Fc6393",
        "CRV": "0xD533a949740bb3306d119CC777fa900bA034cd52",
        "UNI": "0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984",
    },
    10: {
        "WETH": "0x4200000000000000000000000000000000000006",
        "USDC": "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85",
        "USDT": "0x94b008aA00579c1307B0EF2c499aD98a8ce58e58",
        "DAI": "0xDA10009cBd5D07dd0CeCc66161FC93D7c9000da1",
        "OP": "0x4200000000000000000000000000000000000042",
        "wstETH": "0x1F32b1c2345538c0c6f582fCB022739c4A194Ebb",
        "BAL": "0xFE8B128bA8C78aabC59d4c64cEE7fF28e9379921",
    },
    137: {
        "WETH": "0x7ceB23fD6bC0adD59E62ac25578270cFf1b9f619",
        "WMATIC": "0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270",
        "USDC": "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359",
        "USDT": "0xc2132D05D31c914a87C6611C10748AEb04B58e8F",
        "DAI": "0x8f3Cf7ad23Cd3CaDbD9735AFf958023239c6A063",
        "WBTC": "0x1BFD67037B42Cf73acF2047067bd4F2C47D9BfD6",
        "BAL": "0x9a71012B13CA4d3D0Cdc72A177DF3ef03b0E76A3",
        "AAVE": "0xD6DF932A45C0f255f85145f286eA0b292B21C90B",
        "CRV": "0x172370d5Cd63279eFa6d502DAB29171933a610AF",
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

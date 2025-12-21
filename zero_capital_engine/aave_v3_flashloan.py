#!/usr/bin/env python3
"""
Aave V3 Flash Loan Provider
Integrates with Aave V3 Pool for flash loans across multiple chains
Fee: 0.05% (5 bps) - lowest in DeFi
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from decimal import Decimal
from web3 import Web3

logger = logging.getLogger(__name__)

AAVE_V3_POOL_ADDRESSES: Dict[int, str] = {
    1: "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2",
    42161: "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
    8453: "0xA238Dd80C259a72e81d7e4664a9801593F98d1c5",
    10: "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
    137: "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
    43114: "0x794a61358D6845594F94dc1DB02A252b5b4814aD",
    534352: "0x11fCfe756c05AD438e312a7fd934381537D3cFfe",
}

AAVE_V3_DATA_PROVIDER: Dict[int, str] = {
    42161: "0x69FA688f1Dc47d4B5d8029D5a35FB7a548310654",
    8453: "0x2d8A3C5677189723C4cB8873CfC9C8976FDF38Ac",
}

SUPPORTED_TOKENS: Dict[int, Dict[str, str]] = {
    42161: {
        "WETH": "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
        "USDC": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
        "USDT": "0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9",
        "DAI": "0xDA10009cBd5D07dd0CeCc66161FC93D7c9000da1",
        "WBTC": "0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f",
        "ARB": "0x912CE59144191C1204E64559FE8253a0e49E6548",
        "LINK": "0xf97f4df75117a78c1A5a0DBb814Af92458539FB4",
        "GMX": "0xfc5A1A6EB076a2C7aD06eD22C90d7E710E35ad0a",
        "AAVE": "0xba5DdD1f9d7F570dc94a51479a000E3BCE967196",
        "UNI": "0xFa7F8980b0f1E64A2062791cc3b0871572f1F7f0",
        "CRV": "0x11cDb42B0EB46D95f990BeDD4695A6e3fA034978",
        "FRAX": "0x17FC002b466eEc40DaE837Fc4bE5c67993ddBd6F",
        "LDO": "0x13Ad51ed4F1B7e9Dc168d8a00cB3f4dDD85EfA60",
        "RDNT": "0x3082CC23568eA640225c2467653dB90e9250AaA0",
        "PENDLE": "0x0c880f6761F1af8d9Aa9C466984b80DAb9a8c9e8",
        "STG": "0x6694340fc020c5E6B96567843da2df01b2CE1eb6",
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
        "LINK": "0x514910771AF9Ca656af840dff83E8264EcF986CA",
        "AAVE": "0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
        "UNI": "0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984",
        "MKR": "0x9f8F72aA9304c8B593d555F12eF6589cC3A579A2",
        "SNX": "0xC011a73ee8576Fb46F5E1c5751cA3B9Fe0af2a6F",
        "CRV": "0xD533a949740bb3306d119CC777fa900bA034cd52",
        "LDO": "0x5A98FcBEA516Cf06857215779Fd812CA3beF1B32",
        "RPL": "0xD33526068D116cE69F19A9ee46F0bd304F21A51f",
        "wstETH": "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0",
        "rETH": "0xae78736Cd615f374D3085123A210448E74Fc6393",
    },
    10: {
        "WETH": "0x4200000000000000000000000000000000000006",
        "USDC": "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85",
        "USDT": "0x94b008aA00579c1307B0EF2c499aD98a8ce58e58",
        "DAI": "0xDA10009cBd5D07dd0CeCc66161FC93D7c9000da1",
        "WBTC": "0x68f180fcCe6836688e9084f035309E29Bf0A2095",
        "OP": "0x4200000000000000000000000000000000000042",
        "LINK": "0x350a791Bfc2C21F9Ed5d10980Dad2e2638ffa7f6",
        "wstETH": "0x1F32b1c2345538c0c6f582fCB022739c4A194Ebb",
        "rETH": "0x9Bcef72be871e61ED4fBbc7630889beE758eb81D",
    },
    137: {
        "WETH": "0x7ceB23fD6bC0adD59E62ac25578270cFf1b9f619",
        "WMATIC": "0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270",
        "USDC": "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359",
        "USDT": "0xc2132D05D31c914a87C6611C10748AEb04B58e8F",
        "DAI": "0x8f3Cf7ad23Cd3CaDbD9735AFf958023239c6A063",
        "WBTC": "0x1BFD67037B42Cf73acF2047067bd4F2C47D9BfD6",
        "LINK": "0x53E0bca35eC356BD5ddDFebbD1Fc0fD03FaBad39",
        "AAVE": "0xD6DF932A45C0f255f85145f286eA0b292B21C90B",
        "BAL": "0x9a71012B13CA4d3D0Cdc72A177DF3ef03b0E76A3",
        "CRV": "0x172370d5Cd63279eFa6d502DAB29171933a610AF",
    },
}

POOL_ABI = [
    {
        "inputs": [
            {"internalType": "address", "name": "receiverAddress", "type": "address"},
            {"internalType": "address[]", "name": "assets", "type": "address[]"},
            {"internalType": "uint256[]", "name": "amounts", "type": "uint256[]"},
            {"internalType": "uint256[]", "name": "interestRateModes", "type": "uint256[]"},
            {"internalType": "address", "name": "onBehalfOf", "type": "address"},
            {"internalType": "bytes", "name": "params", "type": "bytes"},
            {"internalType": "uint16", "name": "referralCode", "type": "uint16"}
        ],
        "name": "flashLoan",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "receiverAddress", "type": "address"},
            {"internalType": "address", "name": "asset", "type": "address"},
            {"internalType": "uint256", "name": "amount", "type": "uint256"},
            {"internalType": "bytes", "name": "params", "type": "bytes"},
            {"internalType": "uint16", "name": "referralCode", "type": "uint16"}
        ],
        "name": "flashLoanSimple",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "FLASHLOAN_PREMIUM_TOTAL",
        "outputs": [{"internalType": "uint128", "name": "", "type": "uint128"}],
        "stateMutability": "view",
        "type": "function"
    },
]

DATA_PROVIDER_ABI = [
    {
        "inputs": [{"internalType": "address", "name": "asset", "type": "address"}],
        "name": "getReserveData",
        "outputs": [
            {"internalType": "uint256", "name": "unbacked", "type": "uint256"},
            {"internalType": "uint256", "name": "accruedToTreasuryScaled", "type": "uint256"},
            {"internalType": "uint256", "name": "totalAToken", "type": "uint256"},
            {"internalType": "uint256", "name": "totalStableDebt", "type": "uint256"},
            {"internalType": "uint256", "name": "totalVariableDebt", "type": "uint256"},
            {"internalType": "uint256", "name": "liquidityRate", "type": "uint256"},
            {"internalType": "uint256", "name": "variableBorrowRate", "type": "uint256"},
            {"internalType": "uint256", "name": "stableBorrowRate", "type": "uint256"},
            {"internalType": "uint256", "name": "averageStableBorrowRate", "type": "uint256"},
            {"internalType": "uint256", "name": "liquidityIndex", "type": "uint256"},
            {"internalType": "uint256", "name": "variableBorrowIndex", "type": "uint256"},
            {"internalType": "uint40", "name": "lastUpdateTimestamp", "type": "uint40"},
        ],
        "stateMutability": "view",
        "type": "function"
    },
]


@dataclass
class AaveFlashLoanQuote:
    """Quote for Aave flash loan"""
    chain_id: int
    token: str
    token_address: str
    amount: int
    fee_bps: int
    fee_amount: int
    available_liquidity: int
    pool_address: str
    can_execute: bool
    reason: str = ""


class AaveV3FlashLoanProvider:
    """
    Aave V3 Flash Loan Provider
    
    Features:
    - 0.05% fee (5 bps) - lowest in DeFi
    - Multi-asset flash loans in single transaction
    - Available on 7+ chains
    - High liquidity pools
    """
    
    FEE_BPS = 5
    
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
                    logger.info(f"Connected to chain {chain_id}")
            except Exception as e:
                logger.warning(f"Failed to connect to chain {chain_id}: {e}")
    
    def get_pool_address(self, chain_id: int) -> Optional[str]:
        """Get Aave V3 Pool address for chain"""
        return AAVE_V3_POOL_ADDRESSES.get(chain_id)
    
    def is_chain_supported(self, chain_id: int) -> bool:
        """Check if chain is supported"""
        return chain_id in AAVE_V3_POOL_ADDRESSES
    
    def get_supported_tokens(self, chain_id: int) -> Dict[str, str]:
        """Get supported tokens for chain"""
        return SUPPORTED_TOKENS.get(chain_id, {})
    
    def get_token_address(self, chain_id: int, token_symbol: str) -> Optional[str]:
        """Get token address by symbol"""
        tokens = SUPPORTED_TOKENS.get(chain_id, {})
        return tokens.get(token_symbol.upper())
    
    async def get_available_liquidity(self, chain_id: int, token_address: str) -> int:
        """Get available liquidity for flash loans"""
        try:
            w3 = self.web3_instances.get(chain_id)
            if not w3:
                return 0
            
            data_provider_addr = AAVE_V3_DATA_PROVIDER.get(chain_id)
            if not data_provider_addr:
                return 0
            
            contract = w3.eth.contract(
                address=Web3.to_checksum_address(data_provider_addr),
                abi=DATA_PROVIDER_ABI
            )
            
            reserve_data = contract.functions.getReserveData(
                Web3.to_checksum_address(token_address)
            ).call()
            
            total_atoken = reserve_data[2]
            total_debt = reserve_data[3] + reserve_data[4]
            available = total_atoken - total_debt
            
            return max(0, available)
            
        except Exception as e:
            logger.error(f"Error getting liquidity for {token_address} on chain {chain_id}: {e}")
            return 0
    
    async def get_flash_loan_quote(
        self,
        chain_id: int,
        token_symbol: str,
        amount: int
    ) -> AaveFlashLoanQuote:
        """Get flash loan quote with fee calculation"""
        pool_address = self.get_pool_address(chain_id)
        if not pool_address:
            return AaveFlashLoanQuote(
                chain_id=chain_id,
                token=token_symbol,
                token_address="",
                amount=amount,
                fee_bps=self.FEE_BPS,
                fee_amount=0,
                available_liquidity=0,
                pool_address="",
                can_execute=False,
                reason=f"Chain {chain_id} not supported"
            )
        
        token_address = self.get_token_address(chain_id, token_symbol)
        if not token_address:
            return AaveFlashLoanQuote(
                chain_id=chain_id,
                token=token_symbol,
                token_address="",
                amount=amount,
                fee_bps=self.FEE_BPS,
                fee_amount=0,
                available_liquidity=0,
                pool_address=pool_address,
                can_execute=False,
                reason=f"Token {token_symbol} not supported on chain {chain_id}"
            )
        
        available = await self.get_available_liquidity(chain_id, token_address)
        fee_amount = (amount * self.FEE_BPS) // 10000
        
        can_execute = amount <= available
        reason = "" if can_execute else f"Insufficient liquidity: need {amount}, available {available}"
        
        return AaveFlashLoanQuote(
            chain_id=chain_id,
            token=token_symbol,
            token_address=token_address,
            amount=amount,
            fee_bps=self.FEE_BPS,
            fee_amount=fee_amount,
            available_liquidity=available,
            pool_address=pool_address,
            can_execute=can_execute,
            reason=reason
        )
    
    def encode_flash_loan_call(
        self,
        chain_id: int,
        receiver: str,
        assets: List[str],
        amounts: List[int],
        params: bytes = b"",
        referral_code: int = 0
    ) -> Optional[Dict[str, Any]]:
        """Encode flash loan function call for transaction"""
        pool_address = self.get_pool_address(chain_id)
        if not pool_address:
            return None
        
        w3 = self.web3_instances.get(chain_id)
        if not w3:
            w3 = Web3()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(pool_address),
            abi=POOL_ABI
        )
        
        interest_rate_modes = [0] * len(assets)
        
        checksum_assets = [Web3.to_checksum_address(a) for a in assets]
        checksum_receiver = Web3.to_checksum_address(receiver)
        
        data = contract.encodeABI(
            fn_name="flashLoan",
            args=[
                checksum_receiver,
                checksum_assets,
                amounts,
                interest_rate_modes,
                checksum_receiver,
                params,
                referral_code
            ]
        )
        
        return {
            "to": pool_address,
            "data": data,
            "value": 0,
            "chain_id": chain_id
        }
    
    def encode_flash_loan_simple(
        self,
        chain_id: int,
        receiver: str,
        asset: str,
        amount: int,
        params: bytes = b"",
        referral_code: int = 0
    ) -> Optional[Dict[str, Any]]:
        """Encode simple (single asset) flash loan call"""
        pool_address = self.get_pool_address(chain_id)
        if not pool_address:
            return None
        
        w3 = self.web3_instances.get(chain_id)
        if not w3:
            w3 = Web3()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(pool_address),
            abi=POOL_ABI
        )
        
        data = contract.encodeABI(
            fn_name="flashLoanSimple",
            args=[
                Web3.to_checksum_address(receiver),
                Web3.to_checksum_address(asset),
                amount,
                params,
                referral_code
            ]
        )
        
        return {
            "to": pool_address,
            "data": data,
            "value": 0,
            "chain_id": chain_id
        }
    
    def get_provider_info(self) -> Dict[str, Any]:
        """Get provider information"""
        return {
            "name": "Aave V3",
            "fee_bps": self.FEE_BPS,
            "fee_percent": "0.05%",
            "supported_chains": list(AAVE_V3_POOL_ADDRESSES.keys()),
            "features": [
                "Multi-asset flash loans",
                "Lowest fee in DeFi (0.05%)",
                "High liquidity",
                "Battle-tested security",
                "7+ chain support"
            ],
            "pool_addresses": AAVE_V3_POOL_ADDRESSES,
            "connected_chains": list(self.web3_instances.keys())
        }


aave_provider = AaveV3FlashLoanProvider()

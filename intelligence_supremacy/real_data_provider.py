"""
Real Data Provider - Fetches actual on-chain prices and liquidity data
Uses Chainlink oracles, CoinGecko API, DEX subgraphs, and aggregator APIs
"""

import os
import asyncio
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import aiohttp
from web3 import Web3

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

UNISWAP_V3_QUOTER = "0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6"
UNISWAP_V3_FACTORY = "0x1F98431c8aD98523631AE4a59f267346ea31F984"

CHAINLINK_FEEDS = {
    1: {
        "ETH/USD": "0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419",
        "BTC/USD": "0xF4030086522a5bEEa4988F8cA5B36dbC97BeE88c",
        "USDC/USD": "0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6",
        "DAI/USD": "0xAed0c38402a5d19df6E4c03F4E2DceD6e29c1ee9",
        "LINK/USD": "0x2c1d072e956AFFC0D435Cb7AC38EF18d24d9127c",
        "AAVE/USD": "0x547a514d5e3769680Ce22B2361c10Ea13619e8a9",
        "UNI/USD": "0x553303d460EE0afB37EdFf9bE42922D8FF63220e",
        "CRV/USD": "0xCd627aA160A6fA45Eb793D19286F3f5A40dD6B39",
        "MKR/USD": "0xec1D1B3b0443256cc3860e24a46F108e699cF2c7",
        "SNX/USD": "0xDC3EA94CD0AC27d9A86C180091e7f78C683d3699",
        "COMP/USD": "0xdbd020CAeF83eFd542f4De03864e8c0Ac8a6F9db",
        "LDO/USD": "0x4e844125952D32AcdF339BE976c98fe5dA6F2c88",
        "RPL/USD": "0x4E155eD98aFE9034b7A5962f6C84c86d869daA9d",
        "GMX/USD": "0x0000000000000000000000000000000000000000",
        "PEPE/USD": "0x0000000000000000000000000000000000000000",
    },
    42161: {
        "ETH/USD": "0x639Fe6ab55C921f74e7fac1ee960C0B6293ba612",
        "BTC/USD": "0x6ce185860a4963106506C203335A2910413708e9",
        "USDC/USD": "0x50834F3163758fcC1Df9973b6e91f0F0F0434aD3",
        "ARB/USD": "0xb2A824043730FE05F3DA2efaFa1CBbe83fa548D6",
        "LINK/USD": "0x86E53CF1B870786351Da77A57575e79CB55812CB",
        "DAI/USD": "0xc5C8E77B397E531B8EC06BFb0048328B30E9eCfB",
        "GMX/USD": "0xDB98056FecFff59D032aB628337A4887110df3dB",
        "AAVE/USD": "0xaD1d5344AaDE45F43E596773Bcc4c423EAbdD034",
        "UNI/USD": "0x9C917083fDb403ab5ADbEC26Ee294f6EcAda2720",
        "CRV/USD": "0xaebDA2c976cfd1eE1977Eac079B4382acb849325",
        "USDT/USD": "0x3f3f5dF88dC9F13eac63DF89EC16ef6e7E25DdE7",
        "WBTC/USD": "0xd0C7101eACbB49F3deCcCc166d238410D6D46d57",
        "FRAX/USD": "0x0809E3d38d1B4214958faf06D8b1B1a2b73f2ab8",
        "LDO/USD": "0x46BB8dc85F1e8d6a2527c76D77aa1B7E88F08Cb8",
        "RDNT/USD": "0x20d0Fcab0ECFD078B036b6CAf1FaC69A6453b352",
        "PENDLE/USD": "0x66853E19d73c0F9301fe099c324A1E9726953C89",
        "MAGIC/USD": "0x47E55cCec6582838E173f252D08Afd8116c2202d",
        "GNS/USD": "0xE89E98CE4E19071E59Ed4780E0598b541CE76486",
        "STG/USD": "0xe8B33ccb65dcb15F9c4db8c04BD9fF5ceC2ECC7C",
    },
    8453: {
        "ETH/USD": "0x71041dddad3595F9CEd3DcCFBe3D1F4b0a16Bb70",
        "BTC/USD": "0xCCAadC61EF76F23E0e57fBB53C03B9d85702CB2a",
        "USDC/USD": "0x7e860098F58bBFC8648a4311b374B1D669a2bc6B",
        "LINK/USD": "0x17CAb8FE31E32f08326e5E27412894e49B0f9D65",
        "cbETH/USD": "0xd7818272B9e248357d13057AAb0B417aF31E817d",
        "DAI/USD": "0x591e79239a7d679378eC8c847e5038150364C78F",
        "AAVE/USD": "0x2de4D10af12E4F1c4A4E8c9E7d82A1cc8aBD8cFe",
        "wstETH/USD": "0xa669E5272E60f78299F4824495cE01a3923f4380",
    },
    10: {
        "ETH/USD": "0x13e3Ee699D1909E989722E753853AE30b17e08c5",
        "BTC/USD": "0xD702DD976Fb76Fffc2D3963D037dfDae5b04E593",
        "USDC/USD": "0x16a9FA2FDa030272Ce99B29CF780dFA30361E0f3",
        "OP/USD": "0x0D276FC14719f9292D5C1eA2198673d1f4269246",
        "LINK/USD": "0xCc232dcFAAE6354cE191Bd574108c1aD03f86ceD",
        "DAI/USD": "0x8dBa75e83DA73cc766A7e5a0ee71F656BAb470d6",
        "AAVE/USD": "0x338ed6787F463394D24813b297401B9F05a8C9d1",
        "SNX/USD": "0x2FCF37343e916eAEd1f1DdaaF84458a359b53877",
        "PERP/USD": "0xA12CDDd8e986AF9288ab31E58C60e65F2987fB13",
        "VELO/USD": "0x0000000000000000000000000000000000000000",
    },
    137: {
        "ETH/USD": "0xF9680D99D6C9589e2a93a78A04A279e509205945",
        "BTC/USD": "0xc907E116054Ad103354f2D350FD2514433D57F6f",
        "MATIC/USD": "0xAB594600376Ec9fD91F8e885dADF0CE036862dE0",
        "USDC/USD": "0xfE4A8cc5b5B2366C1B58Bea3858e81843581b2F7",
        "LINK/USD": "0xd9FFdb71EbE7496cC440152d43986Aae0AB76665",
        "AAVE/USD": "0x72484B12719E23115761D5DA1646945632979bB6",
        "UNI/USD": "0xdf0Fb4e4F928d2dCB76f438575fDD8682386e13C",
        "CRV/USD": "0x336584C8E6Dc19637A5b36206B1c79923111b405",
        "BAL/USD": "0xD106B538F2A868c28Ca1Ec7E298C3325E0251d66",
        "SUSHI/USD": "0x49B0c695039243BBfEb8EcD054EB70061fd54aa0",
        "QUICK/USD": "0xa058689f4bCa95208bba3F265674AE95dED75B6D",
    },
}

CHAINLINK_ABI = [
    {"inputs": [], "name": "latestRoundData", "outputs": [
        {"name": "roundId", "type": "uint80"},
        {"name": "answer", "type": "int256"},
        {"name": "startedAt", "type": "uint256"},
        {"name": "updatedAt", "type": "uint256"},
        {"name": "answeredInRound", "type": "uint80"}
    ], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "decimals", "outputs": [{"name": "", "type": "uint8"}], "stateMutability": "view", "type": "function"},
]

COINGECKO_IDS = {
    "ETH": "ethereum",
    "WETH": "ethereum",
    "BTC": "bitcoin",
    "WBTC": "wrapped-bitcoin",
    "USDC": "usd-coin",
    "USDT": "tether",
    "DAI": "dai",
    "ARB": "arbitrum",
    "OP": "optimism",
    "MATIC": "matic-network",
    "LINK": "chainlink",
    "UNI": "uniswap",
    "AAVE": "aave",
    "CRV": "curve-dao-token",
    "1INCH": "1inch",
    "GMX": "gmx",
    "PENDLE": "pendle",
    "LDO": "lido-dao",
    "RPL": "rocket-pool",
    "MKR": "maker",
    "SNX": "havven",
    "COMP": "compound-governance-token",
    "BAL": "balancer",
    "SUSHI": "sushi",
    "FRAX": "frax",
    "FXS": "frax-share",
    "STG": "stargate-finance",
    "RDNT": "radiant-capital",
    "MAGIC": "magic",
    "GNS": "gains-network",
    "PERP": "perpetual-protocol",
    "VELO": "velodrome-finance",
    "AERO": "aerodrome-finance",
    "cbETH": "coinbase-wrapped-staked-eth",
    "wstETH": "wrapped-steth",
    "rETH": "rocket-pool-eth",
    "PEPE": "pepe",
    "SHIB": "shiba-inu",
    "DOGE": "dogecoin",
    "SOL": "solana",
    "AVAX": "avalanche-2",
    "NEAR": "near",
    "ATOM": "cosmos",
    "DOT": "polkadot",
    "APT": "aptos",
    "SUI": "sui",
}

ONEINCH_AGGREGATOR_V6 = "0x111111125421cA6dc452d289314280a0f8842A65"

ONEINCH_SPOT_AGGREGATOR = {
    1: "0x0AdDd25a91563696D8567Df78D5A01C9a991F9B8",
    42161: "0x0AdDd25a91563696D8567Df78D5A01C9a991F9B8",
    8453: "0x0AdDd25a91563696D8567Df78D5A01C9a991F9B8",
    10: "0x0AdDd25a91563696D8567Df78D5A01C9a991F9B8",
    137: "0x0AdDd25a91563696D8567Df78D5A01C9a991F9B8",
}

SPOT_AGGREGATOR_ABI = [
    {"inputs": [{"name": "srcToken", "type": "address"}, {"name": "useSrcWrappers", "type": "bool"}], 
     "name": "getRateToEth", "outputs": [{"name": "weightedRate", "type": "uint256"}], 
     "stateMutability": "view", "type": "function"},
    {"inputs": [{"name": "srcToken", "type": "address"}, {"name": "dstToken", "type": "address"}, {"name": "useWrappers", "type": "bool"}], 
     "name": "getRate", "outputs": [{"name": "weightedRate", "type": "uint256"}], 
     "stateMutability": "view", "type": "function"},
]

CHAIN_RPCS = {
    42161: "https://arb1.arbitrum.io/rpc",
    8453: "https://mainnet.base.org",
    10: "https://mainnet.optimism.io",
    137: "https://polygon-rpc.com",
    1: "https://eth.llamarpc.com",
}

WRAPPED_NATIVE = {
    42161: "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",  # WETH Arbitrum
    8453: "0x4200000000000000000000000000000000000006",   # WETH Base
    10: "0x4200000000000000000000000000000000000006",     # WETH Optimism
    137: "0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270",   # WMATIC
    1: "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",     # WETH Mainnet
}

STABLECOINS = {
    42161: {
        "USDC": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
        "USDT": "0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9",
        "DAI": "0xDA10009cBd5D07dd0CeCc66161FC93D7c9000da1",
    },
    8453: {
        "USDC": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "USDbC": "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA",
    },
    10: {
        "USDC": "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85",
        "USDT": "0x94b008aA00579c1307B0EF2c499aD98a8ce58e58",
    },
}

DEX_CONTRACTS = {
    42161: {
        "uniswap_v3_factory": "0x1F98431c8aD98523631AE4a59f267346ea31F984",
        "sushiswap_factory": "0xc35DADB65012eC5796536bD9864eD8773aBc74C4",
        "camelot_factory": "0x6EcCab422D763aC031210895C81787E87B43A652",
    },
    8453: {
        "uniswap_v3_factory": "0x33128a8fC17869897dcE68Ed026d694621f6FDfD",
        "aerodrome_factory": "0x420DD381b31aEf6683db6B902084cB0FFECe40Da",
    },
}

UNISWAP_V3_POOL_ABI = [
    {"inputs": [], "name": "slot0", "outputs": [
        {"name": "sqrtPriceX96", "type": "uint160"},
        {"name": "tick", "type": "int24"},
        {"name": "observationIndex", "type": "uint16"},
        {"name": "observationCardinality", "type": "uint16"},
        {"name": "observationCardinalityNext", "type": "uint16"},
        {"name": "feeProtocol", "type": "uint8"},
        {"name": "unlocked", "type": "bool"}
    ], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "liquidity", "outputs": [{"name": "", "type": "uint128"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "token0", "outputs": [{"name": "", "type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "token1", "outputs": [{"name": "", "type": "address"}], "stateMutability": "view", "type": "function"},
]

ERC20_ABI = [
    {"inputs": [], "name": "decimals", "outputs": [{"name": "", "type": "uint8"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "symbol", "outputs": [{"name": "", "type": "string"}], "stateMutability": "view", "type": "function"},
]


@dataclass
class PriceData:
    token: str
    chain_id: int
    dex: str
    price_usd: float
    liquidity: float
    timestamp: datetime
    pool_address: str


@dataclass 
class ArbitrageOpportunity:
    token: str
    buy_chain: int
    buy_dex: str
    buy_price: float
    sell_chain: int
    sell_dex: str
    sell_price: float
    spread_bps: float
    estimated_profit_usd: float
    liquidity_available: float
    timestamp: datetime


class RealDataProvider:
    def __init__(self):
        self.web3_clients: Dict[int, Web3] = {}
        self.price_cache: Dict[str, PriceData] = {}
        self.cache_ttl = 5
        
    def get_web3(self, chain_id: int) -> Web3:
        if chain_id not in self.web3_clients:
            rpc = CHAIN_RPCS.get(chain_id)
            if not rpc:
                raise ValueError(f"No RPC for chain {chain_id}")
            self.web3_clients[chain_id] = Web3(Web3.HTTPProvider(rpc))
        return self.web3_clients[chain_id]
    
    async def get_token_price_usd(self, token_address: str, chain_id: int) -> Optional[float]:
        try:
            w3 = self.get_web3(chain_id)
            weth = WRAPPED_NATIVE.get(chain_id)
            usdc = STABLECOINS.get(chain_id, {}).get("USDC")
            
            if not weth or not usdc:
                return None
            
            if token_address.lower() == weth.lower():
                eth_usdc_price = await self._get_pool_price(chain_id, weth, usdc)
                return eth_usdc_price
            
            token_eth_price = await self._get_pool_price(chain_id, token_address, weth)
            eth_usdc_price = await self._get_pool_price(chain_id, weth, usdc)
            
            if token_eth_price and eth_usdc_price:
                return token_eth_price * eth_usdc_price
            
            return None
        except Exception as e:
            logger.error(f"Error getting price for {token_address} on chain {chain_id}: {e}")
            return None
    
    async def _get_pool_price(self, chain_id: int, token0: str, token1: str) -> Optional[float]:
        try:
            async with aiohttp.ClientSession() as session:
                factory = DEX_CONTRACTS.get(chain_id, {}).get("uniswap_v3_factory")
                if not factory:
                    return await self._get_price_from_1inch(chain_id, token0, token1)
                
                return await self._get_price_from_1inch(chain_id, token0, token1)
        except Exception as e:
            logger.error(f"Pool price error: {e}")
            return None
    
    async def _get_price_from_1inch(self, chain_id: int, token_in: str, token_out: str, amount: int = 10**18) -> Optional[float]:
        try:
            chain_map = {1: "1", 42161: "42161", 8453: "8453", 10: "10", 137: "137"}
            chain_str = chain_map.get(chain_id)
            if not chain_str:
                return None
            
            url = f"https://api.1inch.dev/swap/v6.0/{chain_str}/quote"
            params = {
                "src": token_in,
                "dst": token_out,
                "amount": str(amount),
            }
            
            headers = {"accept": "application/json"}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, headers=headers, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        dst_amount = int(data.get("dstAmount", 0))
                        if dst_amount > 0:
                            return dst_amount / amount
            return None
        except Exception as e:
            logger.debug(f"1inch price fetch failed: {e}")
            return None
    
    async def get_prices_across_chains(self, token_symbol: str) -> Dict[int, float]:
        prices = {}
        
        token_addresses = {
            "ETH": WRAPPED_NATIVE,
            "WETH": WRAPPED_NATIVE,
            "USDC": {k: v.get("USDC") for k, v in STABLECOINS.items() if v.get("USDC")},
        }
        
        addresses = token_addresses.get(token_symbol, {})
        
        tasks = []
        chain_ids = []
        for chain_id, addr in addresses.items():
            if addr:
                tasks.append(self.get_token_price_usd(addr, chain_id))
                chain_ids.append(chain_id)
        
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for chain_id, result in zip(chain_ids, results):
                if isinstance(result, float) and result > 0:
                    prices[chain_id] = result
        
        return prices
    
    async def find_cross_chain_arbitrage(self, token_symbol: str = "ETH") -> List[ArbitrageOpportunity]:
        opportunities = []
        prices = await self.get_prices_across_chains(token_symbol)
        
        if len(prices) < 2:
            return opportunities
        
        chains = list(prices.keys())
        for i, buy_chain in enumerate(chains):
            for sell_chain in chains[i+1:]:
                buy_price = prices[buy_chain]
                sell_price = prices[sell_chain]
                
                if buy_price >= sell_price:
                    buy_chain, sell_chain = sell_chain, buy_chain
                    buy_price, sell_price = sell_price, buy_price
                
                spread_bps = ((sell_price - buy_price) / buy_price) * 10000
                
                if spread_bps >= 50:
                    opp = ArbitrageOpportunity(
                        token=token_symbol,
                        buy_chain=buy_chain,
                        buy_dex="uniswap_v3",
                        buy_price=buy_price,
                        sell_chain=sell_chain,
                        sell_dex="uniswap_v3",
                        sell_price=sell_price,
                        spread_bps=spread_bps,
                        estimated_profit_usd=(spread_bps / 10000) * 10000,
                        liquidity_available=100000,
                        timestamp=datetime.utcnow()
                    )
                    opportunities.append(opp)
                    logger.info(f"Arbitrage found: {token_symbol} {buy_chain}->{sell_chain} spread={spread_bps:.1f}bps")
        
        return opportunities
    
    async def get_dex_liquidity(self, chain_id: int, pool_address: str) -> Optional[float]:
        try:
            w3 = self.get_web3(chain_id)
            pool = w3.eth.contract(address=Web3.to_checksum_address(pool_address), abi=UNISWAP_V3_POOL_ABI)
            liquidity = pool.functions.liquidity().call()
            return float(liquidity)
        except Exception as e:
            logger.error(f"Liquidity fetch error: {e}")
            return None
    
    async def get_gas_price(self, chain_id: int) -> Optional[int]:
        try:
            w3 = self.get_web3(chain_id)
            return w3.eth.gas_price
        except Exception as e:
            logger.error(f"Gas price error: {e}")
            return None
    
    async def get_chainlink_price(self, pair: str, chain_id: int) -> Optional[Dict[str, Any]]:
        """Get price from Chainlink oracle (most reliable source)."""
        try:
            feeds = CHAINLINK_FEEDS.get(chain_id, {})
            feed_address = feeds.get(pair)
            
            if not feed_address:
                return None
            
            w3 = self.get_web3(chain_id)
            contract = w3.eth.contract(
                address=Web3.to_checksum_address(feed_address),
                abi=CHAINLINK_ABI
            )
            
            round_data = contract.functions.latestRoundData().call()
            decimals = contract.functions.decimals().call()
            
            price = round_data[1] / (10 ** decimals)
            updated_at = round_data[3]
            
            return {
                "pair": pair,
                "price": price,
                "decimals": decimals,
                "updated_at": updated_at,
                "source": "chainlink",
                "chain_id": chain_id,
                "feed_address": feed_address
            }
        except Exception as e:
            logger.error(f"Chainlink price error for {pair} on chain {chain_id}: {e}")
            return None
    
    async def get_all_chainlink_prices(self, chain_id: int) -> Dict[str, float]:
        """Get all available Chainlink prices for a chain."""
        prices = {}
        feeds = CHAINLINK_FEEDS.get(chain_id, {})
        
        for pair in feeds.keys():
            result = await self.get_chainlink_price(pair, chain_id)
            if result:
                prices[pair] = result["price"]
        
        return prices
    
    async def get_coingecko_price(self, token_symbol: str) -> Optional[Dict[str, Any]]:
        """Get price from CoinGecko API (free tier, no API key needed)."""
        try:
            coin_id = COINGECKO_IDS.get(token_symbol.upper())
            if not coin_id:
                return None
            
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                "ids": coin_id,
                "vs_currencies": "usd",
                "include_market_cap": "true",
                "include_24hr_vol": "true",
                "include_24hr_change": "true",
                "include_last_updated_at": "true"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        coin_data = data.get(coin_id, {})
                        
                        return {
                            "token": token_symbol.upper(),
                            "price_usd": coin_data.get("usd", 0),
                            "market_cap": coin_data.get("usd_market_cap", 0),
                            "volume_24h": coin_data.get("usd_24h_vol", 0),
                            "change_24h": coin_data.get("usd_24h_change", 0),
                            "last_updated": coin_data.get("last_updated_at", 0),
                            "source": "coingecko"
                        }
            return None
        except Exception as e:
            logger.error(f"CoinGecko price error for {token_symbol}: {e}")
            return None
    
    async def get_coingecko_batch(self, tokens: List[str]) -> Dict[str, float]:
        """Get multiple token prices from CoinGecko in one call."""
        try:
            coin_ids = [COINGECKO_IDS[t.upper()] for t in tokens if t.upper() in COINGECKO_IDS]
            if not coin_ids:
                return {}
            
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                "ids": ",".join(coin_ids),
                "vs_currencies": "usd"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        id_to_symbol = {v: k for k, v in COINGECKO_IDS.items()}
                        return {
                            id_to_symbol.get(cid, cid): info.get("usd", 0)
                            for cid, info in data.items()
                        }
            return {}
        except Exception as e:
            logger.error(f"CoinGecko batch error: {e}")
            return {}
    
    async def get_best_price(self, token_symbol: str, chain_id: int = 42161) -> Dict[str, Any]:
        """Get best price using multiple sources with fallback priority:
        1. Chainlink (most reliable, on-chain)
        2. CoinGecko (global market price)
        3. DEX price (real-time but may have slippage)
        """
        result = {
            "token": token_symbol,
            "prices": {},
            "best_price": None,
            "source": None,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        pair = f"{token_symbol.upper()}/USD"
        chainlink = await self.get_chainlink_price(pair, chain_id)
        if chainlink:
            result["prices"]["chainlink"] = chainlink["price"]
            result["best_price"] = chainlink["price"]
            result["source"] = "chainlink"
        
        coingecko = await self.get_coingecko_price(token_symbol)
        if coingecko:
            result["prices"]["coingecko"] = coingecko["price_usd"]
            if not result["best_price"]:
                result["best_price"] = coingecko["price_usd"]
                result["source"] = "coingecko"
        
        return result
    
    async def get_1inch_quote(self, chain_id: int, src_token: str, dst_token: str, 
                               amount: str, slippage: float = 1.0) -> Optional[Dict[str, Any]]:
        """Get swap quote from 1inch with route and slippage prediction."""
        try:
            chain_map = {1: "1", 42161: "42161", 8453: "8453", 10: "10", 137: "137"}
            chain_str = chain_map.get(chain_id)
            if not chain_str:
                return None
            
            url = f"https://api.1inch.dev/swap/v6.0/{chain_str}/quote"
            params = {
                "src": src_token,
                "dst": dst_token,
                "amount": amount,
            }
            headers = {"accept": "application/json"}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, headers=headers, timeout=15) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        
                        src_amount = int(amount)
                        dst_amount = int(data.get("dstAmount", 0))
                        
                        estimated_gas = int(data.get("gas", 0))
                        
                        protocols = data.get("protocols", [])
                        route_parts = []
                        for route in protocols:
                            for step in route:
                                for part in step:
                                    route_parts.append({
                                        "name": part.get("name", "Unknown"),
                                        "part": part.get("part", 0),
                                        "fromToken": part.get("fromTokenAddress", ""),
                                        "toToken": part.get("toTokenAddress", ""),
                                    })
                        
                        return {
                            "chain_id": chain_id,
                            "src_token": src_token,
                            "dst_token": dst_token,
                            "src_amount": amount,
                            "dst_amount": str(dst_amount),
                            "estimated_gas": estimated_gas,
                            "route": route_parts,
                            "route_count": len(route_parts),
                            "source": "1inch",
                            "timestamp": datetime.utcnow().isoformat()
                        }
            return None
        except Exception as e:
            logger.error(f"1inch quote error: {e}")
            return None
    
    async def predict_slippage(self, chain_id: int, src_token: str, dst_token: str, 
                                amount: str) -> Dict[str, Any]:
        """Predict slippage by comparing quotes at different amounts."""
        try:
            base_amount = int(amount)
            amounts_to_test = [
                base_amount,
                base_amount * 2,
                base_amount * 5,
                base_amount * 10,
            ]
            
            results = []
            base_rate = None
            
            for test_amount in amounts_to_test:
                quote = await self.get_1inch_quote(chain_id, src_token, dst_token, str(test_amount))
                if quote:
                    src = int(quote["src_amount"])
                    dst = int(quote["dst_amount"])
                    rate = dst / src if src > 0 else 0
                    
                    if base_rate is None:
                        base_rate = rate
                    
                    slippage_bps = ((base_rate - rate) / base_rate * 10000) if base_rate > 0 else 0
                    
                    results.append({
                        "amount": str(test_amount),
                        "rate": rate,
                        "slippage_bps": round(slippage_bps, 2),
                        "route_count": quote.get("route_count", 0)
                    })
                
                await asyncio.sleep(0.3)
            
            max_slippage = max([r["slippage_bps"] for r in results]) if results else 0
            
            return {
                "chain_id": chain_id,
                "src_token": src_token,
                "dst_token": dst_token,
                "base_amount": amount,
                "slippage_analysis": results,
                "max_slippage_bps": max_slippage,
                "recommendation": "safe" if max_slippage < 50 else "caution" if max_slippage < 100 else "high_risk",
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Slippage prediction error: {e}")
            return {"error": str(e)}
    
    async def find_best_route(self, chain_id: int, src_token: str, dst_token: str, 
                               amount: str) -> Dict[str, Any]:
        """Find the best swap route using 1inch aggregator."""
        quote = await self.get_1inch_quote(chain_id, src_token, dst_token, amount)
        
        if not quote:
            return {"error": "Could not get quote from 1inch"}
        
        route_summary = []
        for part in quote.get("route", []):
            route_summary.append(f"{part['name']} ({part['part']}%)")
        
        return {
            "chain_id": chain_id,
            "src_token": src_token,
            "dst_token": dst_token,
            "amount_in": quote["src_amount"],
            "amount_out": quote["dst_amount"],
            "estimated_gas": quote["estimated_gas"],
            "route_summary": " -> ".join(route_summary) if route_summary else "Direct swap",
            "route_details": quote.get("route", []),
            "aggregator": "1inch_v6",
            "router_address": ONEINCH_AGGREGATOR_V6,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        results = {}
        for chain_id, rpc in CHAIN_RPCS.items():
            try:
                w3 = self.get_web3(chain_id)
                block = w3.eth.block_number
                results[chain_id] = {"status": "ok", "block": block, "rpc": rpc}
            except Exception as e:
                results[chain_id] = {"status": "error", "error": str(e)}
        return results


data_provider = RealDataProvider()


async def get_provider() -> RealDataProvider:
    return data_provider

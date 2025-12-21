"""
Chain-Aware DEX and Liquidity Pool Registry

Maps DEXes, routers, and factory contracts to their specific chain deployments.
Only chain-relevant DEXes are returned for arbitrage scanning.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ChainDEX:
    """DEX configuration for a specific chain"""
    dex_name: str
    chain_id: int
    chain_name: str
    router_address: str
    factory_address: str
    quoter_address: str = ""
    dex_type: str = "uniswap_v2"
    fee_tiers: List[int] = field(default_factory=list)
    supported_assets: List[str] = field(default_factory=list)
    tvl_usd: float = 0
    enabled: bool = True
    notes: str = ""


CHAIN_DEX_REGISTRY: Dict[int, List[ChainDEX]] = {
    1: [
        ChainDEX(
            dex_name="uniswap_v3",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            router_address="0xE592427A0AEce92De3Edee1F18E0157C05861564",
            factory_address="0x1F98431c8aD98523631AE4a59f267346ea31F984",
            quoter_address="0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 3000, 10000],
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "UNI", "LINK", "AAVE", "wstETH"],
            tvl_usd=4_000_000_000,
            notes="Primary Uniswap V3"
        ),
        ChainDEX(
            dex_name="uniswap_v2",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            router_address="0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D",
            factory_address="0x5C69bEe701ef814a2B6a3EDD4B1652CB9cc5aA6f",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC"],
            tvl_usd=1_500_000_000,
        ),
        ChainDEX(
            dex_name="sushiswap",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            router_address="0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F",
            factory_address="0xC0AEe478e3658e2610c5F7A4A2E1777cE9e4f2Ac",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "SUSHI"],
            tvl_usd=500_000_000,
        ),
        ChainDEX(
            dex_name="curve",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            router_address="0x99a58482BD75cbab83b27EC03CA68fF489b5788f",
            factory_address="0xB9fC157394Af804a3578134A6585C0dc9cc990d4",
            dex_type="curve",
            fee_tiers=[400],
            supported_assets=["USDC", "USDT", "DAI", "FRAX", "LUSD", "stETH", "ETH", "3CRV"],
            tvl_usd=2_000_000_000,
            notes="Stablecoin specialist"
        ),
        ChainDEX(
            dex_name="balancer_v2",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            router_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            factory_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            dex_type="balancer",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "DAI", "wstETH", "rETH", "BAL"],
            tvl_usd=1_000_000_000,
        ),
        ChainDEX(
            dex_name="pancakeswap_v3",
            chain_id=1,
            chain_name="Ethereum Mainnet",
            router_address="0x13f4EA83D0bd40E75C8222255bc855a974568Dd4",
            factory_address="0x0BFbCF9fa4f9C56B0F40a671Ad40E0805A091865",
            quoter_address="0xB048Bbc1Ee6b733FFfCFb9e9CeF7375518e25997",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 2500, 10000],
            supported_assets=["WETH", "USDC", "USDT", "CAKE"],
            tvl_usd=200_000_000,
        ),
    ],
    42161: [
        ChainDEX(
            dex_name="uniswap_v3",
            chain_id=42161,
            chain_name="Arbitrum One",
            router_address="0xE592427A0AEce92De3Edee1F18E0157C05861564",
            factory_address="0x1F98431c8aD98523631AE4a59f267346ea31F984",
            quoter_address="0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 3000, 10000],
            supported_assets=["WETH", "USDC", "USDT", "DAI", "WBTC", "ARB", "GMX"],
            tvl_usd=800_000_000,
        ),
        ChainDEX(
            dex_name="sushiswap",
            chain_id=42161,
            chain_name="Arbitrum One",
            router_address="0x1b02dA8Cb0d097eB8D57A175b88c7D8b47997506",
            factory_address="0xc35DADB65012eC5796536bD9864eD8773aBc74C4",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDT", "ARB", "SUSHI"],
            tvl_usd=100_000_000,
        ),
        ChainDEX(
            dex_name="camelot",
            chain_id=42161,
            chain_name="Arbitrum One",
            router_address="0xc873fEcbd354f5A56E00E710B90EF4201db2448d",
            factory_address="0x6EcCab422D763aC031210895C81787E87B43A652",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "ARB", "GRAIL", "GMX"],
            tvl_usd=150_000_000,
            notes="Arbitrum native DEX"
        ),
        ChainDEX(
            dex_name="gmx",
            chain_id=42161,
            chain_name="Arbitrum One",
            router_address="0xaBBc5F99639c9B6bCb58544ddf04EFA6802F4064",
            factory_address="0x489ee077994B6658eAfA855C308275EAd8097C4A",
            dex_type="gmx",
            fee_tiers=[30],
            supported_assets=["WETH", "WBTC", "USDC", "USDT", "DAI", "LINK", "UNI"],
            tvl_usd=500_000_000,
            notes="Perpetuals DEX"
        ),
        ChainDEX(
            dex_name="curve",
            chain_id=42161,
            chain_name="Arbitrum One",
            router_address="0x2191718CD32d02B8E60BAdFFeA33E4B5DD9A0A0D",
            factory_address="0xb17b674D9c5CB2e441F8e196a2f048A81355d031",
            dex_type="curve",
            fee_tiers=[400],
            supported_assets=["USDC", "USDT", "DAI", "FRAX", "wstETH"],
            tvl_usd=200_000_000,
        ),
        ChainDEX(
            dex_name="balancer_v2",
            chain_id=42161,
            chain_name="Arbitrum One",
            router_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            factory_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            dex_type="balancer",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "wstETH", "rETH", "BAL", "ARB"],
            tvl_usd=150_000_000,
        ),
    ],
    8453: [
        ChainDEX(
            dex_name="uniswap_v3",
            chain_id=8453,
            chain_name="Base",
            router_address="0x2626664c2603336E57B271c5C0b26F421741e481",
            factory_address="0x33128a8fC17869897dcE68Ed026d694621f6FDfD",
            quoter_address="0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 3000, 10000],
            supported_assets=["WETH", "USDC", "USDbC", "cbETH", "DAI"],
            tvl_usd=400_000_000,
        ),
        ChainDEX(
            dex_name="aerodrome",
            chain_id=8453,
            chain_name="Base",
            router_address="0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43",
            factory_address="0x420DD381b31aEf6683db6B902084cB0FFECe40Da",
            dex_type="velodrome",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "USDbC", "cbETH", "AERO"],
            tvl_usd=500_000_000,
            notes="Base native DEX - Velodrome fork"
        ),
        ChainDEX(
            dex_name="baseswap",
            chain_id=8453,
            chain_name="Base",
            router_address="0x327Df1E6de05895d2ab08513aaDD9313Fe505d86",
            factory_address="0xFDa619b6d20975be80A10332cD39b9a4b0FAa8BB",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDbC", "BSWAP"],
            tvl_usd=50_000_000,
        ),
        ChainDEX(
            dex_name="sushiswap",
            chain_id=8453,
            chain_name="Base",
            router_address="0x6BDED42c6DA8FBf0d2bA55B2fa120C5e0c8D7891",
            factory_address="0x71524B4f93c58fcbF659783284E38825f0622859",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "SUSHI"],
            tvl_usd=30_000_000,
        ),
        ChainDEX(
            dex_name="balancer_v2",
            chain_id=8453,
            chain_name="Base",
            router_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            factory_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            dex_type="balancer",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "cbETH", "BAL"],
            tvl_usd=50_000_000,
        ),
    ],
    10: [
        ChainDEX(
            dex_name="uniswap_v3",
            chain_id=10,
            chain_name="Optimism",
            router_address="0xE592427A0AEce92De3Edee1F18E0157C05861564",
            factory_address="0x1F98431c8aD98523631AE4a59f267346ea31F984",
            quoter_address="0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 3000, 10000],
            supported_assets=["WETH", "USDC", "USDT", "DAI", "OP", "wstETH"],
            tvl_usd=300_000_000,
        ),
        ChainDEX(
            dex_name="velodrome",
            chain_id=10,
            chain_name="Optimism",
            router_address="0xa062aE8A9c5e11aaA026fc2670B0D65cCc8B2858",
            factory_address="0xF1046053aa5682b4F9a81b5481394DA16BE5FF5a",
            dex_type="velodrome",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "OP", "VELO", "wstETH", "SNX"],
            tvl_usd=400_000_000,
            notes="Optimism native DEX"
        ),
        ChainDEX(
            dex_name="sushiswap",
            chain_id=10,
            chain_name="Optimism",
            router_address="0x4C5D5234f232BD2D76B96aA33F5AE4FCF0E4BFAb",
            factory_address="0xFbc12984689e5f15626Bad03Ad60160Fe98B303C",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "OP", "SUSHI"],
            tvl_usd=30_000_000,
        ),
        ChainDEX(
            dex_name="curve",
            chain_id=10,
            chain_name="Optimism",
            router_address="0x0DCDED3545D565bA3B19E683431381007245d983",
            factory_address="0x2db0E83599a91b508Ac268a6197b8B14F5e72840",
            dex_type="curve",
            fee_tiers=[400],
            supported_assets=["USDC", "USDT", "DAI", "FRAX", "sUSD"],
            tvl_usd=100_000_000,
        ),
        ChainDEX(
            dex_name="balancer_v2",
            chain_id=10,
            chain_name="Optimism",
            router_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            factory_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            dex_type="balancer",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "wstETH", "rETH", "BAL", "OP"],
            tvl_usd=80_000_000,
        ),
    ],
    137: [
        ChainDEX(
            dex_name="uniswap_v3",
            chain_id=137,
            chain_name="Polygon",
            router_address="0xE592427A0AEce92De3Edee1F18E0157C05861564",
            factory_address="0x1F98431c8aD98523631AE4a59f267346ea31F984",
            quoter_address="0xb27308f9F90D607463bb33eA1BeBb41C27CE5AB6",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 3000, 10000],
            supported_assets=["WMATIC", "WETH", "USDC", "USDT", "DAI", "WBTC"],
            tvl_usd=200_000_000,
        ),
        ChainDEX(
            dex_name="quickswap_v3",
            chain_id=137,
            chain_name="Polygon",
            router_address="0xf5b509bB0909a69B1c207E495f687a596C168E12",
            factory_address="0x411b0fAcC3489691f28ad58c47006AF5E3Ab3A28",
            dex_type="algebra",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WMATIC", "WETH", "USDC", "USDT", "QUICK"],
            tvl_usd=100_000_000,
            notes="Polygon native - Algebra fork"
        ),
        ChainDEX(
            dex_name="sushiswap",
            chain_id=137,
            chain_name="Polygon",
            router_address="0x1b02dA8Cb0d097eB8D57A175b88c7D8b47997506",
            factory_address="0xc35DADB65012eC5796536bD9864eD8773aBc74C4",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WMATIC", "WETH", "USDC", "SUSHI"],
            tvl_usd=50_000_000,
        ),
        ChainDEX(
            dex_name="curve",
            chain_id=137,
            chain_name="Polygon",
            router_address="0x0DCDED3545D565bA3B19E683431381007245d983",
            factory_address="0x722272D36ef0Da72FF51c5A65Db7b870E2e8D4ee",
            dex_type="curve",
            fee_tiers=[400],
            supported_assets=["USDC", "USDT", "DAI", "FRAX", "am3CRV"],
            tvl_usd=80_000_000,
        ),
        ChainDEX(
            dex_name="balancer_v2",
            chain_id=137,
            chain_name="Polygon",
            router_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            factory_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            dex_type="balancer",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WMATIC", "WETH", "USDC", "wstETH", "BAL"],
            tvl_usd=60_000_000,
        ),
    ],
    43114: [
        ChainDEX(
            dex_name="trader_joe_v2",
            chain_id=43114,
            chain_name="Avalanche",
            router_address="0xb4315e873dBcf96Ffd0acd8EA43f689D8c20fB30",
            factory_address="0x8e42f2F4101563bF679975178e880FD87d3eFd4e",
            dex_type="trader_joe",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WAVAX", "USDC", "USDT", "WETH", "WBTC", "JOE"],
            tvl_usd=200_000_000,
            notes="Avalanche native DEX"
        ),
        ChainDEX(
            dex_name="pangolin",
            chain_id=43114,
            chain_name="Avalanche",
            router_address="0xE54Ca86531e17Ef3616d22Ca28b0D458b6C89106",
            factory_address="0xefa94DE7a4656D787667C749f7E1223D71E9FD88",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WAVAX", "USDC", "PNG", "WETH"],
            tvl_usd=50_000_000,
        ),
        ChainDEX(
            dex_name="uniswap_v3",
            chain_id=43114,
            chain_name="Avalanche",
            router_address="0xbb00FF08d01D300023C629E8fFfFcb65A5a578cE",
            factory_address="0x740b1c1de25031C31FF4fC9A62f554A55cdC1baD",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 3000, 10000],
            supported_assets=["WAVAX", "USDC", "USDT", "WETH"],
            tvl_usd=100_000_000,
        ),
        ChainDEX(
            dex_name="curve",
            chain_id=43114,
            chain_name="Avalanche",
            router_address="0x0DCDED3545D565bA3B19E683431381007245d983",
            factory_address="0xb17b674D9c5CB2e441F8e196a2f048A81355d031",
            dex_type="curve",
            fee_tiers=[400],
            supported_assets=["USDC", "USDT", "DAI", "av3CRV"],
            tvl_usd=60_000_000,
        ),
        ChainDEX(
            dex_name="balancer_v2",
            chain_id=43114,
            chain_name="Avalanche",
            router_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            factory_address="0xBA12222222228d8Ba445958a75a0704d566BF2C8",
            dex_type="balancer",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WAVAX", "USDC", "WETH", "sAVAX"],
            tvl_usd=40_000_000,
        ),
    ],
    56: [
        ChainDEX(
            dex_name="pancakeswap_v3",
            chain_id=56,
            chain_name="BNB Chain",
            router_address="0x13f4EA83D0bd40E75C8222255bc855a974568Dd4",
            factory_address="0x0BFbCF9fa4f9C56B0F40a671Ad40E0805A091865",
            quoter_address="0xB048Bbc1Ee6b733FFfCFb9e9CeF7375518e25997",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 2500, 10000],
            supported_assets=["WBNB", "USDC", "USDT", "BUSD", "CAKE", "ETH", "BTCB"],
            tvl_usd=1_500_000_000,
            notes="BNB Chain dominant DEX"
        ),
        ChainDEX(
            dex_name="pancakeswap_v2",
            chain_id=56,
            chain_name="BNB Chain",
            router_address="0x10ED43C718714eb63d5aA57B78B54704E256024E",
            factory_address="0xcA143Ce32Fe78f1f7019d7d551a6402fC5350c73",
            dex_type="uniswap_v2",
            fee_tiers=[2500],
            supported_assets=["WBNB", "USDC", "USDT", "BUSD", "CAKE"],
            tvl_usd=800_000_000,
        ),
        ChainDEX(
            dex_name="biswap",
            chain_id=56,
            chain_name="BNB Chain",
            router_address="0x3a6d8cA21D1CF76F653A67577FA0D27453350dD8",
            factory_address="0x858E3312ed3A876947EA49d572A7C42DE08af7EE",
            dex_type="uniswap_v2",
            fee_tiers=[1000],
            supported_assets=["WBNB", "USDT", "BUSD", "BSW"],
            tvl_usd=100_000_000,
        ),
        ChainDEX(
            dex_name="thena",
            chain_id=56,
            chain_name="BNB Chain",
            router_address="0xd4ae6eCA985340Dd434D38F470aCCce4DC78D109",
            factory_address="0xAFD89d21BdB66d00817d4153E055830B1c2B3970",
            dex_type="velodrome",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WBNB", "USDC", "USDT", "THE", "ETH"],
            tvl_usd=80_000_000,
            notes="BSC Velodrome fork"
        ),
    ],
    534352: [
        ChainDEX(
            dex_name="ambient",
            chain_id=534352,
            chain_name="Scroll",
            router_address="0xaaaaAAAACB71BF2C8CaE522EA5fa455571A74106",
            factory_address="0xaaaaAAAACB71BF2C8CaE522EA5fa455571A74106",
            dex_type="ambient",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "USDT", "wstETH"],
            tvl_usd=50_000_000,
            notes="Scroll native DEX"
        ),
        ChainDEX(
            dex_name="syncswap",
            chain_id=534352,
            chain_name="Scroll",
            router_address="0x80e38291e06339d10AAB483C65695D004dBD5C69",
            factory_address="0x37BAc764494c8db4E54BDE72f6965beA9fa0AC2d",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDT"],
            tvl_usd=30_000_000,
        ),
    ],
    324: [
        ChainDEX(
            dex_name="syncswap",
            chain_id=324,
            chain_name="zkSync Era",
            router_address="0x2da10A1e27bF85cEdD8FFb1AbBe97e53391C0295",
            factory_address="0xf2DAd89f2788a8CD54625C60b55cD3d2D0ACa7Cb",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDT", "ZK"],
            tvl_usd=80_000_000,
            notes="zkSync native DEX"
        ),
        ChainDEX(
            dex_name="mute",
            chain_id=324,
            chain_name="zkSync Era",
            router_address="0x8B791913eB07C32779a16750e3868aA8495F5964",
            factory_address="0x40be1cBa6C5B47cDF9da7f963B6F761F4C60627D",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "MUTE"],
            tvl_usd=20_000_000,
        ),
        ChainDEX(
            dex_name="pancakeswap_v3",
            chain_id=324,
            chain_name="zkSync Era",
            router_address="0xD70C70AD87aa8D45b8D59600342FB3AEe76E3c68",
            factory_address="0x1BB72E0CbbEA93c08f535fc7856E0338D7F7a8aB",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 2500, 10000],
            supported_assets=["WETH", "USDC", "USDT", "CAKE"],
            tvl_usd=40_000_000,
        ),
    ],
    59144: [
        ChainDEX(
            dex_name="syncswap",
            chain_id=59144,
            chain_name="Linea",
            router_address="0x80e38291e06339d10AAB483C65695D004dBD5C69",
            factory_address="0x37BAc764494c8db4E54BDE72f6965beA9fa0AC2d",
            dex_type="uniswap_v2",
            fee_tiers=[3000],
            supported_assets=["WETH", "USDC", "USDT"],
            tvl_usd=40_000_000,
        ),
        ChainDEX(
            dex_name="lynex",
            chain_id=59144,
            chain_name="Linea",
            router_address="0x610D2f07b7EdC67565160F587F37636194C34E74",
            factory_address="0xBc7695Fd00E3b32D08124b7a4287493aEE99f9ee",
            dex_type="velodrome",
            fee_tiers=[100, 500, 3000],
            supported_assets=["WETH", "USDC", "LYNX", "wstETH"],
            tvl_usd=50_000_000,
            notes="Linea native DEX"
        ),
        ChainDEX(
            dex_name="pancakeswap_v3",
            chain_id=59144,
            chain_name="Linea",
            router_address="0x678Aa4bF4E210cf2166753e054d5b7c31cc7fa86",
            factory_address="0x0BFbCF9fa4f9C56B0F40a671Ad40E0805A091865",
            dex_type="uniswap_v3",
            fee_tiers=[100, 500, 2500, 10000],
            supported_assets=["WETH", "USDC", "USDT", "CAKE"],
            tvl_usd=30_000_000,
        ),
    ],
}


class ChainDEXRegistry:
    """
    Chain-aware DEX and liquidity pool registry.
    Returns only DEXes available on the specified chain.
    """
    
    def __init__(self):
        self.registry = CHAIN_DEX_REGISTRY
        logger.info(f"Chain DEX Registry initialized with {len(self.registry)} chains")
    
    def get_dexes_for_chain(self, chain_id: int) -> List[ChainDEX]:
        """Get all DEXes available on a specific chain"""
        dexes = self.registry.get(chain_id, [])
        return [d for d in dexes if d.enabled]
    
    def get_dex_by_name(self, chain_id: int, dex_name: str) -> Optional[ChainDEX]:
        """Get specific DEX on a chain"""
        dexes = self.get_dexes_for_chain(chain_id)
        for d in dexes:
            if d.dex_name == dex_name:
                return d
        return None
    
    def get_dexes_for_asset(self, chain_id: int, asset: str) -> List[ChainDEX]:
        """Get all DEXes that support an asset on a chain"""
        dexes = self.get_dexes_for_chain(chain_id)
        return [d for d in dexes if asset.upper() in [a.upper() for a in d.supported_assets]]
    
    def get_v3_dexes(self, chain_id: int) -> List[ChainDEX]:
        """Get Uniswap V3 style DEXes for a chain"""
        dexes = self.get_dexes_for_chain(chain_id)
        return [d for d in dexes if d.dex_type in ["uniswap_v3", "algebra"]]
    
    def get_v2_dexes(self, chain_id: int) -> List[ChainDEX]:
        """Get Uniswap V2 style DEXes for a chain"""
        dexes = self.get_dexes_for_chain(chain_id)
        return [d for d in dexes if d.dex_type == "uniswap_v2"]
    
    def get_chain_summary(self, chain_id: int) -> Dict[str, Any]:
        """Get summary of DEX options on a chain"""
        dexes = self.get_dexes_for_chain(chain_id)
        if not dexes:
            return {"chain_id": chain_id, "error": "No DEXes found"}
        
        all_assets = set()
        for d in dexes:
            all_assets.update(d.supported_assets)
        
        total_tvl = sum(d.tvl_usd for d in dexes)
        
        return {
            "chain_id": chain_id,
            "chain_name": dexes[0].chain_name,
            "total_dexes": len(dexes),
            "v3_dexes": len([d for d in dexes if d.dex_type in ["uniswap_v3", "algebra"]]),
            "v2_dexes": len([d for d in dexes if d.dex_type == "uniswap_v2"]),
            "supported_assets": sorted(list(all_assets)),
            "total_tvl_usd": total_tvl,
            "dexes": [
                {
                    "name": d.dex_name,
                    "type": d.dex_type,
                    "router_address": d.router_address,
                    "factory_address": d.factory_address,
                    "quoter_address": d.quoter_address if d.quoter_address else None,
                    "fee_tiers": d.fee_tiers,
                    "assets": d.supported_assets,
                    "tvl_usd": d.tvl_usd,
                    "notes": d.notes
                }
                for d in sorted(dexes, key=lambda x: x.tvl_usd, reverse=True)
            ]
        }
    
    def get_arbitrage_routes(self, chain_id: int, asset: str) -> List[Dict]:
        """Get potential arbitrage routes for an asset between DEXes"""
        dexes = self.get_dexes_for_asset(chain_id, asset)
        if len(dexes) < 2:
            return []
        
        routes = []
        for i, dex_a in enumerate(dexes):
            for dex_b in dexes[i+1:]:
                routes.append({
                    "asset": asset.upper(),
                    "dex_a": {
                        "name": dex_a.dex_name,
                        "router": dex_a.router_address,
                        "type": dex_a.dex_type
                    },
                    "dex_b": {
                        "name": dex_b.dex_name,
                        "router": dex_b.router_address,
                        "type": dex_b.dex_type
                    },
                    "potential": "high" if dex_a.dex_type != dex_b.dex_type else "medium"
                })
        return routes
    
    def get_all_supported_chains(self) -> List[int]:
        """Get all chains with DEX support"""
        return list(self.registry.keys())
    
    def get_global_summary(self) -> Dict[str, Any]:
        """Get global DEX capability summary"""
        all_dexes = set()
        all_assets = set()
        total_tvl = 0
        
        for chain_id, dexes in self.registry.items():
            for d in dexes:
                all_dexes.add(d.dex_name)
                all_assets.update(d.supported_assets)
                total_tvl += d.tvl_usd
        
        return {
            "total_chains": len(self.registry),
            "chains": list(self.registry.keys()),
            "unique_dexes": sorted(list(all_dexes)),
            "dex_count": len(all_dexes),
            "unique_assets": sorted(list(all_assets)),
            "asset_count": len(all_assets),
            "total_tvl_usd": total_tvl,
            "total_tvl_formatted": f"${total_tvl / 1_000_000_000:.1f}B"
        }


chain_dex_registry = ChainDEXRegistry()

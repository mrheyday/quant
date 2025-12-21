"""
Auto-Deploy Funder - Uses profits to fund deployments on additional chains
Monitors profit vault balance and triggers cross-chain deployments when sufficient
"""

import os
import asyncio
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from web3 import Web3
from eth_account import Account

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROFIT_VAULT = "0x73B3b1dE0F489c5279e555121d2b84B0d3C9D801"

DEPLOYED_CONTRACTS = {
    "FlashLoanEngine": "0xa67b1f5b444A620d2530A3A099Da557405AdE90C",
    "RiskEngine": "0xBE9D16D1fEdb89e9D33bEF2b0a518594f0182356",
    "QuantumArbitrage": "0xe4b133F5751466267a0A8AD62F2246a6a90F3Cc8",
    "CrossChainRouter": "0x61F0647F7DD31afe3BBA330d5008A16034010d35",
    "MEVProtector": "0x44f2468b17de771aCB153a98EddCa7263841450b",
    "DeterministicMultiFlashLoan": "0xfaAA8BE0a0D5Ca725e4413680E78E3C72047A308",
    "ORCHH_ASPRegistry": "0x47cc53F7C9A7dFb4021e3e5FF0b9b81cf7B61F8B",
    "ORCHH_Executor": "0xEbD2d5e3Fe94511b88e9125b0c87Fea16b85373f",
}

@dataclass
class ChainConfig:
    chain_id: int
    name: str
    rpc_url: str
    native_symbol: str
    deployed: bool
    deploy_cost_eth: float
    bridge_address: Optional[str] = None

CHAIN_CONFIGS: Dict[int, ChainConfig] = {
    42161: ChainConfig(42161, "Arbitrum", "https://arb1.arbitrum.io/rpc", "ETH", True, 0.0003),
    8453: ChainConfig(8453, "Base", "https://mainnet.base.org", "ETH", True, 0.0002),
    10: ChainConfig(10, "Optimism", "https://mainnet.optimism.io", "ETH", False, 0.008),
    137: ChainConfig(137, "Polygon", "https://polygon-rpc.com", "MATIC", False, 0.01),
    534352: ChainConfig(534352, "Scroll", "https://rpc.scroll.io", "ETH", False, 0.0003),
    59144: ChainConfig(59144, "Linea", "https://rpc.linea.build", "ETH", False, 0.0003),
    324: ChainConfig(324, "zkSync", "https://mainnet.era.zksync.io", "ETH", False, 0.0007),
    43114: ChainConfig(43114, "Avalanche", "https://api.avax.network/ext/bc/C/rpc", "AVAX", False, 0.01),
    56: ChainConfig(56, "BSC", "https://bsc-dataseed.binance.org", "BNB", False, 0.002),
}

class AutoDeployFunder:
    def __init__(self):
        self.deployed_chains = {42161, 8453}
        self.pending_chains: List[int] = [10, 137, 534352, 59144, 324]
        self.min_profit_reserve = 0.01
        
    def get_web3(self, chain_id: int) -> Web3:
        config = CHAIN_CONFIGS.get(chain_id)
        if not config:
            raise ValueError(f"Unknown chain: {chain_id}")
        return Web3(Web3.HTTPProvider(config.rpc_url))
    
    async def get_vault_balance(self, chain_id: int) -> float:
        try:
            w3 = self.get_web3(chain_id)
            balance_wei = w3.eth.get_balance(PROFIT_VAULT)
            return float(w3.from_wei(balance_wei, 'ether'))
        except Exception as e:
            logger.error(f"Error getting balance on chain {chain_id}: {e}")
            return 0.0
    
    async def get_total_profits(self) -> Dict[int, float]:
        profits = {}
        for chain_id in self.deployed_chains:
            balance = await self.get_vault_balance(chain_id)
            profits[chain_id] = balance
            config = CHAIN_CONFIGS[chain_id]
            logger.info(f"{config.name}: {balance:.6f} {config.native_symbol}")
        return profits
    
    def get_next_deploy_target(self, available_funds: float) -> Optional[int]:
        for chain_id in self.pending_chains:
            config = CHAIN_CONFIGS[chain_id]
            if available_funds >= config.deploy_cost_eth + self.min_profit_reserve:
                return chain_id
        return None
    
    async def check_and_fund_deployment(self) -> Dict:
        profits = await self.get_total_profits()
        total_available = sum(profits.values())
        
        result = {
            "total_profits": total_available,
            "by_chain": profits,
            "deployed_chains": list(self.deployed_chains),
            "pending_chains": self.pending_chains,
            "next_target": None,
            "funding_needed": None,
        }
        
        next_chain = self.get_next_deploy_target(total_available)
        if next_chain:
            config = CHAIN_CONFIGS[next_chain]
            result["next_target"] = {
                "chain_id": next_chain,
                "name": config.name,
                "cost": config.deploy_cost_eth,
                "ready": True
            }
            logger.info(f"Ready to deploy to {config.name}! Cost: {config.deploy_cost_eth} ETH")
        else:
            if self.pending_chains:
                next_config = CHAIN_CONFIGS[self.pending_chains[0]]
                needed = next_config.deploy_cost_eth + self.min_profit_reserve - total_available
                result["funding_needed"] = {
                    "chain": next_config.name,
                    "amount": max(0, needed),
                    "current": total_available
                }
        
        return result
    
    async def get_deployment_status(self) -> Dict:
        status = {
            "deployed": [],
            "pending": [],
            "profit_vault": PROFIT_VAULT,
            "contracts": DEPLOYED_CONTRACTS,
        }
        
        for chain_id, config in CHAIN_CONFIGS.items():
            chain_info = {
                "chain_id": chain_id,
                "name": config.name,
                "rpc": config.rpc_url,
                "native": config.native_symbol,
                "deploy_cost": config.deploy_cost_eth,
            }
            
            if chain_id in self.deployed_chains:
                balance = await self.get_vault_balance(chain_id)
                chain_info["vault_balance"] = balance
                status["deployed"].append(chain_info)
            else:
                status["pending"].append(chain_info)
        
        return status

auto_funder = AutoDeployFunder()

async def monitor_and_deploy():
    logger.info("Starting Auto-Deploy Funder monitoring...")
    
    while True:
        try:
            result = await auto_funder.check_and_fund_deployment()
            
            if result.get("next_target", {}).get("ready"):
                target = result["next_target"]
                logger.info(f"🚀 Sufficient funds for {target['name']} deployment!")
                
            await asyncio.sleep(300)
            
        except Exception as e:
            logger.error(f"Monitor error: {e}")
            await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(monitor_and_deploy())

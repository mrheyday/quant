"""
ERC-4337 Account Abstraction Bundler Module
Provides alternative gas-free transaction relay via multiple bundler providers
Works alongside Gelato/Flashbots - not replacing them, just adding another layer
"""

import asyncio
import aiohttp
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
from decimal import Decimal

logger = logging.getLogger(__name__)

# ERC-4337 Bundler Providers
BUNDLER_PROVIDERS = {
    "candide": {
        "name": "Candide (Voltaire)",
        "url_template": "https://api.candide.dev/public/v3/{chain_id}",
        "chains": [1, 10, 56, 100, 137, 42161, 8453, 43114, 42220],
        "requires_auth": False,
        "rate_limit": "Rate-limited per IP",
        "supports_paymaster": True,
    },
    "particle": {
        "name": "Particle Network",
        "url_template": "https://bundler.particle.network/{chain_id}",
        "chains": [1, 10, 56, 137, 42161, 8453, 43114],  # Multi-chain
        "requires_auth": False,
        "rate_limit": "No strict limits",
        "supports_paymaster": True,
        "notes": "Fully open-source, omit chain_id for default network",
    },
    "pimlico": {
        "name": "Pimlico",
        "url_template": "https://public.pimlico.io/v2/{chain_id}/rpc",
        "chains": [1, 10, 56, 137, 42161, 8453],
        "requires_auth": False,  # For mainnet, paymaster requires API key
        "rate_limit": "20 requests/minute per IP",
        "supports_paymaster": False,  # Mainnet paymaster requires auth
    },
}

# Chain ID mappings
CHAIN_IDS = {
    "ethereum": 1,
    "optimism": 10,
    "arbitrum": 42161,
    "polygon": 137,
    "base": 8453,
    "avalanche": 43114,
    "binance": 56,
    "celo": 42220,
    "gnosis": 100,
}

CHAIN_NAMES = {v: k for k, v in CHAIN_IDS.items()}


@dataclass
class UserOperation:
    """ERC-4337 User Operation structure"""
    sender: str
    nonce: int
    callData: str
    initCode: str = ""
    accountGasLimits: str = "0x0"
    preVerificationGas: str = "0x0"
    gasFees: str = "0x0"
    paymasterAndData: str = "0x"
    signature: str = "0x"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-RPC compatible dict"""
        return {
            "sender": self.sender,
            "nonce": self.nonce,
            "initCode": self.initCode,
            "callData": self.callData,
            "accountGasLimits": self.accountGasLimits,
            "preVerificationGas": self.preVerificationGas,
            "gasFees": self.gasFees,
            "paymasterAndData": self.paymasterAndData,
            "signature": self.signature,
        }


class ERC4337Bundler:
    """
    ERC-4337 Account Abstraction Bundler
    Provides gas-free transaction relay via public bundler endpoints
    """

    def __init__(self, preferred_provider: str = "candide"):
        """
        Initialize bundler with preferred provider
        
        Args:
            preferred_provider: "candide", "particle", or "pimlico"
        """
        self.preferred_provider = preferred_provider
        self.providers = BUNDLER_PROVIDERS
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        """Context manager entry"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        if self.session:
            await self.session.close()

    def get_bundler_endpoint(self, provider: str, chain_id: int) -> Optional[str]:
        """
        Get bundler endpoint for provider and chain
        
        Args:
            provider: "candide", "particle", "pimlico"
            chain_id: Numeric chain ID
            
        Returns:
            Bundler RPC endpoint URL
        """
        if provider not in self.providers:
            logger.error(f"Unknown provider: {provider}")
            return None

        provider_config = self.providers[provider]
        
        # Check if chain is supported
        if chain_id not in provider_config["chains"]:
            logger.error(
                f"Chain {chain_id} not supported by {provider}. "
                f"Supported: {provider_config['chains']}"
            )
            return None

        # Build endpoint URL
        endpoint = provider_config["url_template"].format(chain_id=chain_id)
        return endpoint

    async def send_user_operation(
        self,
        user_op: UserOperation,
        chain_id: int,
        provider: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send user operation to bundler
        
        Args:
            user_op: ERC-4337 User Operation
            chain_id: Numeric chain ID
            provider: Bundler provider name (defaults to preferred)
            
        Returns:
            Bundler response with user operation hash
        """
        provider = provider or self.preferred_provider
        endpoint = self.get_bundler_endpoint(provider, chain_id)

        if not endpoint:
            return {
                "status": "error",
                "message": f"Bundler endpoint not available for {provider} on chain {chain_id}",
            }

        if not self.session:
            self.session = aiohttp.ClientSession()

        try:
            # Prepare JSON-RPC request
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_sendUserOperation",
                "params": [user_op.to_dict(), endpoint.split("/")[-1]],  # EntryPoint
                "id": 1,
            }

            logger.info(
                f"Sending user operation via {provider} on chain {chain_id}"
            )

            async with self.session.post(endpoint, json=payload) as response:
                data = await response.json()

                if response.status == 200 and "result" in data:
                    return {
                        "status": "success",
                        "provider": provider,
                        "chain_id": chain_id,
                        "user_op_hash": data["result"],
                        "message": "User operation submitted successfully",
                    }
                else:
                    error_msg = data.get("error", {}).get("message", "Unknown error")
                    return {
                        "status": "error",
                        "provider": provider,
                        "chain_id": chain_id,
                        "message": f"Bundler error: {error_msg}",
                    }

        except Exception as e:
            logger.error(f"Error sending user operation: {str(e)}")
            return {
                "status": "error",
                "provider": provider,
                "chain_id": chain_id,
                "message": f"Failed to send: {str(e)}",
            }

    async def estimate_user_operation_gas(
        self,
        user_op: UserOperation,
        chain_id: int,
        provider: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Estimate gas for user operation
        
        Args:
            user_op: ERC-4337 User Operation
            chain_id: Numeric chain ID
            provider: Bundler provider name
            
        Returns:
            Gas estimation results
        """
        provider = provider or self.preferred_provider
        endpoint = self.get_bundler_endpoint(provider, chain_id)

        if not endpoint:
            return {
                "status": "error",
                "message": f"Bundler endpoint not available",
            }

        if not self.session:
            self.session = aiohttp.ClientSession()

        try:
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_estimateUserOperationGas",
                "params": [user_op.to_dict(), endpoint.split("/")[-1]],
                "id": 1,
            }

            async with self.session.post(endpoint, json=payload) as response:
                data = await response.json()

                if response.status == 200 and "result" in data:
                    return {
                        "status": "success",
                        "gas_estimates": data["result"],
                    }
                else:
                    return {
                        "status": "error",
                        "message": data.get("error", {}).get("message"),
                    }

        except Exception as e:
            logger.error(f"Error estimating gas: {str(e)}")
            return {"status": "error", "message": str(e)}

    async def get_user_operation_status(
        self,
        user_op_hash: str,
        chain_id: int,
        provider: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get user operation status
        
        Args:
            user_op_hash: User operation hash from bundler
            chain_id: Numeric chain ID
            provider: Bundler provider name
            
        Returns:
            User operation status
        """
        provider = provider or self.preferred_provider
        endpoint = self.get_bundler_endpoint(provider, chain_id)

        if not endpoint:
            return {"status": "error"}

        if not self.session:
            self.session = aiohttp.ClientSession()

        try:
            payload = {
                "jsonrpc": "2.0",
                "method": "eth_getUserOperationByHash",
                "params": [user_op_hash],
                "id": 1,
            }

            async with self.session.post(endpoint, json=payload) as response:
                data = await response.json()
                return data.get("result", {})

        except Exception as e:
            logger.error(f"Error getting user operation status: {str(e)}")
            return {"status": "error", "message": str(e)}

    def list_providers(self) -> Dict[str, Any]:
        """List all available bundler providers"""
        return {
            "providers": self.providers,
            "recommended": "candide",  # Best coverage and reliability
            "notes": "Each provider supports different chains. Candide has widest coverage.",
        }

    def list_supported_chains(self, provider: str) -> List[int]:
        """List chains supported by provider"""
        if provider not in self.providers:
            return []
        return self.providers[provider]["chains"]


# Convenience function for quick usage
async def submit_user_operation(
    user_op: UserOperation,
    chain_id: int,
    provider: str = "candide",
) -> Dict[str, Any]:
    """
    Submit user operation via ERC-4337 bundler
    
    Example:
        user_op = UserOperation(
            sender="0x...",
            nonce=0,
            callData="0x...",
        )
        result = await submit_user_operation(user_op, chain_id=42161)
    """
    async with ERC4337Bundler(preferred_provider=provider) as bundler:
        return await bundler.send_user_operation(user_op, chain_id, provider)

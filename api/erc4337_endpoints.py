"""
ERC-4337 Account Abstraction Bundler API Endpoints
Layer on top of Gelato/Flashbots for additional gas-free options
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bundler_providers.erc4337_bundler import ERC4337Bundler, UserOperation

router = APIRouter(prefix="/api/v1/erc4337", tags=["ERC-4337 Bundler"])
logger = logging.getLogger(__name__)


class SendUserOperationRequest(BaseModel):
    """Send user operation via ERC-4337 bundler"""
    sender: str
    nonce: int
    call_data: str
    chain_id: int
    init_code: Optional[str] = ""
    account_gas_limits: Optional[str] = "0x0"
    pre_verification_gas: Optional[str] = "0x0"
    gas_fees: Optional[str] = "0x0"
    paymaster_and_data: Optional[str] = "0x"
    signature: Optional[str] = "0x"
    provider: Optional[str] = "candide"  # candide, particle, pimlico


class EstimateGasRequest(BaseModel):
    """Estimate gas for user operation"""
    sender: str
    nonce: int
    call_data: str
    chain_id: int
    provider: Optional[str] = "candide"


@router.get("/providers")
async def list_bundler_providers() -> Dict[str, Any]:
    """List all available ERC-4337 bundler providers"""
    bundler = ERC4337Bundler()
    return bundler.list_providers()


@router.get("/providers/{provider}/chains")
async def get_provider_chains(provider: str) -> Dict[str, Any]:
    """Get chains supported by a specific bundler provider"""
    bundler = ERC4337Bundler()
    chains = bundler.list_supported_chains(provider)
    if not chains:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider}")
    return {
        "provider": provider,
        "supported_chains": chains,
        "chain_names": {
            1: "ethereum",
            10: "optimism",
            42161: "arbitrum",
            137: "polygon",
            8453: "base",
            43114: "avalanche",
            56: "binance",
        }
    }


@router.post("/send")
async def send_user_operation(request: SendUserOperationRequest) -> Dict[str, Any]:
    """
    Send user operation via ERC-4337 bundler
    
    This provides an alternative to Gelato/Flashbots for gas-free transactions.
    Multiple bundler providers are supported for redundancy.
    """
    try:
        user_op = UserOperation(
            sender=request.sender,
            nonce=request.nonce,
            callData=request.call_data,
            initCode=request.init_code or "",
            accountGasLimits=request.account_gas_limits or "0x0",
            preVerificationGas=request.pre_verification_gas or "0x0",
            gasFees=request.gas_fees or "0x0",
            paymasterAndData=request.paymaster_and_data or "0x",
            signature=request.signature or "0x",
        )

        bundler = ERC4337Bundler(preferred_provider=request.provider or "candide")
        
        async with bundler:
            result = await bundler.send_user_operation(
                user_op, 
                request.chain_id,
                request.provider
            )
        
        return result

    except Exception as e:
        logger.error(f"Error sending user operation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/estimate-gas")
async def estimate_gas(request: EstimateGasRequest) -> Dict[str, Any]:
    """Estimate gas for user operation before submission"""
    try:
        user_op = UserOperation(
            sender=request.sender,
            nonce=request.nonce,
            callData=request.call_data,
        )

        bundler = ERC4337Bundler(preferred_provider=request.provider or "candide")
        
        async with bundler:
            result = await bundler.estimate_user_operation_gas(
                user_op,
                request.chain_id,
                request.provider or "candide"
            )
        
        return result

    except Exception as e:
        logger.error(f"Error estimating gas: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{user_op_hash}")
async def get_user_operation_status(
    user_op_hash: str,
    chain_id: int,
    provider: Optional[str] = "candide"
) -> Dict[str, Any]:
    """Get status of submitted user operation"""
    try:
        bundler = ERC4337Bundler(preferred_provider=provider or "candide")
        
        async with bundler:
            result = await bundler.get_user_operation_status(
                user_op_hash,
                chain_id,
                provider
            )
        
        return result

    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/info")
async def bundler_info() -> Dict[str, Any]:
    """Get information about ERC-4337 bundler integration"""
    return {
        "name": "ERC-4337 Account Abstraction Layer",
        "description": "Alternative gas-free transaction relay using account abstraction",
        "status": "✅ Active",
        "providers": {
            "candide": {
                "name": "Candide (Voltaire)",
                "coverage": "Broadest chain coverage",
                "auth_required": False,
            },
            "particle": {
                "name": "Particle Network",
                "coverage": "Multi-chain, fully open-source",
                "auth_required": False,
            },
            "pimlico": {
                "name": "Pimlico",
                "coverage": "Major EVM networks",
                "auth_required": "For mainnet paymaster only",
            }
        },
        "integration_note": "Works alongside Gelato/Flashbots for redundancy",
        "endpoints": [
            "/api/v1/erc4337/providers",
            "/api/v1/erc4337/providers/{provider}/chains",
            "/api/v1/erc4337/send",
            "/api/v1/erc4337/estimate-gas",
            "/api/v1/erc4337/status/{hash}",
        ]
    }

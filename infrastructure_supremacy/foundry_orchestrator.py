"""
Foundry Orchestrator
Python-Foundry bridge for contract deployment and execution.
"""

import subprocess
import json
import os
import re
import shlex
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

try:
    from web3 import Web3
except ImportError:
    Web3 = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pattern for valid Solidity contract names (alphanumeric and underscores only)
VALID_CONTRACT_NAME_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def _validate_contract_name(name: str) -> bool:
    """Validate contract name contains only safe characters."""
    return bool(VALID_CONTRACT_NAME_PATTERN.match(name)) and len(name) <= 128


@dataclass
class DeploymentResult:
    contract_name: str
    address: str
    transaction_hash: str
    block_number: int
    deployer: str
    timestamp: datetime


class FoundryOrchestrator:
    """Orchestrate Foundry operations from Python."""
    
    def __init__(self, rpc_url: Optional[str] = None):
        self.rpc_url = rpc_url or os.environ.get("RPC_URL", "")
        self.w3 = None
        if Web3 and self.rpc_url:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        
        self.contract_addresses: Dict[str, str] = {}
        self.deployment_history: List[DeploymentResult] = []
        self.contracts_dir = "contracts"
        self.status = "initialized"
    
    async def initialize(self):
        """Initialize the Foundry orchestrator."""
        logger.info("Initializing Foundry Orchestrator...")
        
        # Check if Foundry is installed
        try:
            result = subprocess.run(
                ["forge", "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            logger.info(f"Foundry version: {result.stdout.strip()}")
            self.status = "active"
            return True
        except FileNotFoundError:
            logger.warning("Foundry not installed. Some features will be unavailable.")
            self.status = "limited"
            return False
        except Exception as e:
            logger.error(f"Error checking Foundry: {e}")
            return False
    
    def build_contracts(self) -> bool:
        """Build all contracts using Forge."""
        try:
            logger.info("Building contracts...")
            result = subprocess.run(
                ["forge", "build"],
                cwd=self.contracts_dir,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                logger.info("Contracts built successfully")
                return True
            else:
                logger.error(f"Build failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Build error: {e}")
            return False
    
    def run_tests(self, verbose: bool = False) -> Dict[str, Any]:
        """Run Foundry tests."""
        try:
            logger.info("Running tests...")
            cmd = ["forge", "test"]
            if verbose:
                cmd.append("-vvv")
            
            result = subprocess.run(
                cmd,
                cwd=self.contracts_dir,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "errors": result.stderr if result.returncode != 0 else None
            }
            
        except Exception as e:
            logger.error(f"Test error: {e}")
            return {"success": False, "errors": str(e)}
    
    def deploy_contract(
        self,
        script_name: str,
        network: str = "localhost",
        broadcast: bool = False,
        verify: bool = False
    ) -> Optional[Dict[str, Any]]:
        """Deploy contract using Foundry script."""
        try:
            if not re.match(r'^[a-zA-Z0-9_\-\.]+\.s\.sol$', script_name):
                raise ValueError(f"Invalid script name: {script_name}")
            if not re.match(r'^[a-zA-Z0-9_\-]+$', network):
                raise ValueError(f"Invalid network name: {network}")
            
            logger.info(f"Deploying {script_name} to {network}...")
            
            cmd = [
                "forge", "script",
                f"script/{script_name}",
                "--rpc-url", self.rpc_url or f"${network.upper()}_RPC_URL"
            ]
            
            if broadcast:
                cmd.append("--broadcast")
            
            if verify:
                cmd.append("--verify")
            
            cmd.extend(["-vvvv"])
            
            result = subprocess.run(
                cmd,
                cwd=self.contracts_dir,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                addresses = self._extract_addresses_from_output(result.stdout)
                for name, addr in addresses.items():
                    self.contract_addresses[name] = addr
                
                return {
                    "success": True,
                    "addresses": addresses,
                    "output": result.stdout
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr
                }
                
        except Exception as e:
            logger.error(f"Deployment error: {e}")
            return {"success": False, "error": str(e)}
    
    def _extract_addresses_from_output(self, output: str) -> Dict[str, str]:
        """Extract contract addresses from Forge output."""
        addresses = {}
        
        lines = output.split("\n")
        for line in lines:
            if "deployed at:" in line.lower():
                parts = line.split("deployed at:")
                if len(parts) == 2:
                    name = parts[0].strip().split()[-1]
                    address = parts[1].strip().split()[0]
                    if address.startswith("0x"):
                        addresses[name] = address
        
        return addresses
    
    def create_contract(
        self,
        contract_name: str,
        constructor_args: Optional[List[str]] = None
    ) -> Optional[str]:
        """Create (deploy) a single contract."""
        if not _validate_contract_name(contract_name):
            logger.error(f"Invalid contract name: {contract_name}")
            return None
        
        try:
            cmd = [
                "forge", "create",
                f"src/core/{contract_name}.sol:{contract_name}",
                "--rpc-url", self.rpc_url
            ]
            
            if constructor_args:
                sanitized_args = [shlex.quote(arg) for arg in constructor_args]
                cmd.extend(["--constructor-args"] + sanitized_args)
            
            result = subprocess.run(
                cmd,
                cwd=self.contracts_dir,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                address = self._extract_address_from_create(result.stdout)
                if address:
                    self.contract_addresses[contract_name] = address
                return address
            
            return None
            
        except Exception as e:
            logger.error(f"Create error: {e}")
            return None
    
    def _extract_address_from_create(self, output: str) -> Optional[str]:
        """Extract address from forge create output."""
        for line in output.split("\n"):
            if "Deployed to:" in line:
                parts = line.split("Deployed to:")
                if len(parts) == 2:
                    return parts[1].strip()
        return None
    
    def _validate_script_path(self, script_path: str) -> bool:
        """Validate script path is within allowed directory and has valid extension."""
        # Normalize path and prevent directory traversal
        normalized = os.path.normpath(script_path)
        if normalized.startswith('..') or os.path.isabs(normalized):
            return False
        # Must be a .sol or .s.sol file
        if not re.match(r'^[\w\-./]+\.s?\.sol$', normalized):
            return False
        return True

    def _validate_signature(self, sig: str) -> bool:
        """Validate function signature format."""
        # Expect format like "run()" or "deploy(address,uint256)"
        return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*\([^)]*\)$', sig))

    def _sanitize_args(self, args: List[str]) -> List[str]:
        """Sanitize arguments - reject dangerous flags."""
        dangerous_patterns = ['--ffi', '--unlocked', '&&', '||', ';', '|', '$', '`']
        sanitized = []
        for arg in args:
            if any(pattern in arg for pattern in dangerous_patterns):
                raise ValueError(f"Potentially dangerous argument rejected: {arg}")
            sanitized.append(shlex.quote(arg) if ' ' in arg else arg)
        return sanitized

    def execute_script(
        self,
        script_path: str,
        sig: str,
        args: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Execute a Foundry script with specific function."""
        try:
            # Validate inputs to prevent command injection
            if not self._validate_script_path(script_path):
                return {"success": False, "error": "Invalid script path"}
            if not self._validate_signature(sig):
                return {"success": False, "error": "Invalid function signature format"}

            cmd = [
                "forge", "script",
                script_path,
                "--rpc-url", self.rpc_url,
                "--sig", sig
            ]
            
            if args:
                cmd.extend(self._sanitize_args(args))
            
            result = subprocess.run(
                cmd,
                cwd=self.contracts_dir,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error": result.stderr if result.returncode != 0 else None
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_contract_address(self, contract_name: str) -> Optional[str]:
        """Get deployed contract address."""
        return self.contract_addresses.get(contract_name)
    
    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status."""
        return {
            "status": self.status,
            "rpc_url": self.rpc_url[:20] + "..." if self.rpc_url else None,
            "deployed_contracts": len(self.contract_addresses),
            "contracts": list(self.contract_addresses.keys())
        }

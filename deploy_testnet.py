#!/usr/bin/env python3
"""Deploy Quantum DeFi contracts to Avalanche Fuji testnet"""

import os
import json
import sys
from web3 import Web3
from pathlib import Path

# Avalanche Fuji testnet configuration
FUJI_RPC = "https://api.avax-test.network/ext/bc/C/rpc"
FUJI_CHAIN_ID = 43113

# Get private key from environment
PRIVATE_KEY = os.environ.get("PRIVATE_KEY")
if not PRIVATE_KEY:
    print("ERROR: PRIVATE_KEY environment variable not set")
    sys.exit(1)

# Ensure private key has 0x prefix
if not PRIVATE_KEY.startswith("0x"):
    PRIVATE_KEY = "0x" + PRIVATE_KEY

# Connect to Avalanche Fuji
w3 = Web3(Web3.HTTPProvider(FUJI_RPC))
if not w3.is_connected():
    print("ERROR: Failed to connect to Avalanche Fuji testnet")
    sys.exit(1)

print(f"✓ Connected to Avalanche Fuji testnet")
print(f"  Chain ID: {w3.eth.chain_id}")

# Get account from private key
account = w3.eth.account.from_key(PRIVATE_KEY)
print(f"✓ Deployer account: {account.address}")

# Get account balance
balance = w3.eth.get_balance(account.address)
print(f"  Balance: {w3.from_wei(balance, 'ether')} AVAX")

if balance == 0:
    print("WARNING: Account has no balance. You need testnet AVAX to deploy.")
    print("Get testnet AVAX from: https://faucet.avax.network")

# Load compiled contract
contract_file = Path("contracts/out/QuantumArbitrage.sol/QuantumArbitrage.json")
if not contract_file.exists():
    print(f"ERROR: Contract file not found: {contract_file}")
    sys.exit(1)

with open(contract_file) as f:
    contract_data = json.load(f)

abi = contract_data["abi"]
bytecode = contract_data["bytecode"]["object"]

print(f"\n✓ Loaded QuantumArbitrage contract")
print(f"  Bytecode size: {len(bytecode) // 2} bytes")

# Create contract
Contract = w3.eth.contract(abi=abi, bytecode=bytecode)

# Prepare constructor args (FlashLoanEngine and RiskEngine addresses)
# Using zero addresses as placeholders
flashloan_address = "0x0000000000000000000000000000000000000000"
risk_engine_address = "0x0000000000000000000000000000000000000000"

print(f"\n📝 Deploying QuantumArbitrage...")
print(f"  FlashLoanEngine: {flashloan_address}")
print(f"  RiskEngine: {risk_engine_address}")

try:
    # Build deployment transaction
    constructor_tx = Contract.constructor(flashloan_address, risk_engine_address)
    
    # Get nonce
    nonce = w3.eth.get_transaction_count(account.address)
    
    # Estimate gas
    estimated_gas = constructor_tx.estimate_gas({"from": account.address})
    print(f"  Estimated gas: {estimated_gas}")
    
    # Build transaction
    tx = constructor_tx.build_transaction({
        "from": account.address,
        "nonce": nonce,
        "gas": estimated_gas + 10000,  # Add buffer
        "gasPrice": w3.eth.gas_price,
    })
    
    print(f"  Gas price: {w3.from_wei(tx['gasPrice'], 'gwei')} gwei")
    
    # Sign transaction
    signed_tx = account.sign_transaction(tx)
    
    # Send transaction
    tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
    print(f"\n✓ Transaction sent: {tx_hash.hex()}")
    
    # Wait for receipt
    print("⏳ Waiting for confirmation...")
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
    
    if tx_receipt["status"] == 1:
        contract_address = tx_receipt["contractAddress"]
        print(f"\n✅ DEPLOYMENT SUCCESSFUL!")
        print(f"Contract address: {contract_address}")
        print(f"Transaction: https://testnet.snowscan.xyz/tx/{tx_hash.hex()}")
        print(f"Contract: https://testnet.snowscan.xyz/address/{contract_address}")
    else:
        print(f"\n❌ Transaction failed")
        sys.exit(1)
        
except Exception as e:
    print(f"\n❌ Deployment failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

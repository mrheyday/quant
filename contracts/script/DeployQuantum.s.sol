// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Script, console} from "forge-std/Script.sol";
import {QuantumArbitrage} from "../src/core/QuantumArbitrage.sol";
import {FlashLoanEngine} from "../src/core/FlashLoanEngine.sol";
import {RiskEngine} from "../src/core/RiskEngine.sol";
import {CrossChainRouter} from "../src/crosschain/CrossChainRouter.sol";
import {MEVProtector} from "../src/security/MEVProtector.sol";
import {DeterministicMultiFlashLoan} from "../src/core/DeterministicMultiFlashLoan.sol";
import {ORCHH_Executor} from "../src/core/ORCHH_Executor.sol";
import {ORCHH_ASPRegistry} from "../src/core/ORCHH_ASPRegistry.sol";

contract DeployQuantumSystem is Script {
    // Prime Directive: Profit Vault Address
    address constant PROFIT_VAULT = 0x73B3b1dE0F489c5279e555121d2b84B0d3C9D801;
    
    function run() external {
        // Handle private key with or without 0x prefix
        string memory pkStr = vm.envString("PRIVATE_KEY");
        bytes memory pkBytes = bytes(pkStr);
        uint256 deployerPrivateKey;
        
        // Check if it has 0x prefix
        if (pkBytes.length >= 2 && pkBytes[0] == "0" && pkBytes[1] == "x") {
            deployerPrivateKey = vm.envUint("PRIVATE_KEY");
        } else {
            // Add 0x prefix
            deployerPrivateKey = vm.parseUint(string.concat("0x", pkStr));
        }
        
        vm.startBroadcast(deployerPrivateKey);

        // Deploy core components with profit vault (Prime Directive)
        FlashLoanEngine flashLoanEngine = new FlashLoanEngine(PROFIT_VAULT);
        console.log("FlashLoanEngine deployed at:", address(flashLoanEngine));

        RiskEngine riskEngine = new RiskEngine();
        console.log("RiskEngine deployed at:", address(riskEngine));

        // Deploy main arbitrage contract
        QuantumArbitrage quantum = new QuantumArbitrage(
            address(flashLoanEngine),
            address(riskEngine)
        );
        console.log("QuantumArbitrage deployed at:", address(quantum));

        // Deploy cross-chain router with profit vault
        CrossChainRouter crossChainRouter = new CrossChainRouter(PROFIT_VAULT);
        console.log("CrossChainRouter deployed at:", address(crossChainRouter));

        // Deploy MEV protector
        MEVProtector mevProtector = new MEVProtector();
        console.log("MEVProtector deployed at:", address(mevProtector));
        
        // Deploy Deterministic Multi-FlashLoan with profit vault
        DeterministicMultiFlashLoan deterministicFlashLoan = new DeterministicMultiFlashLoan(PROFIT_VAULT);
        console.log("DeterministicMultiFlashLoan deployed at:", address(deterministicFlashLoan));
        
        // Deploy ORCH-H ASP Registry (use deployer as both admin and temporary executor)
        // Executor will be updated after ORCHH_Executor is deployed
        address deployer = vm.addr(deployerPrivateKey);
        ORCHH_ASPRegistry aspRegistry = new ORCHH_ASPRegistry(deployer, deployer);
        console.log("ORCHH_ASPRegistry deployed at:", address(aspRegistry));
        
        // Deploy ORCH-H Executor with profit vault and ASP registry
        ORCHH_Executor orchExecutor = new ORCHH_Executor(PROFIT_VAULT, address(aspRegistry));
        console.log("ORCHH_Executor deployed at:", address(orchExecutor));

        // Authorize QuantumArbitrage in FlashLoanEngine
        flashLoanEngine.setAuthorizedCaller(address(quantum), true);
        flashLoanEngine.setAuthorizedCaller(address(deterministicFlashLoan), true);

        // Authorize QuantumArbitrage in CrossChainRouter
        crossChainRouter.setAuthorizedExecutor(address(quantum), true);
        
        // Authorize in DeterministicMultiFlashLoan
        deterministicFlashLoan.authorizeCaller(address(quantum));
        deterministicFlashLoan.authorizeCaller(address(orchExecutor));

        vm.stopBroadcast();

        console.log("=== Quantum Arbitrage System Deployed Successfully ===");
        console.log("Profit Vault:", PROFIT_VAULT);
    }
}

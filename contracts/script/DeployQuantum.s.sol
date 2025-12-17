// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Script, console} from "forge-std/Script.sol";
import {QuantumArbitrage} from "../src/core/QuantumArbitrage.sol";
import {FlashLoanEngine} from "../src/core/FlashLoanEngine.sol";
import {RiskEngine} from "../src/core/RiskEngine.sol";
import {CrossChainRouter} from "../src/crosschain/CrossChainRouter.sol";
import {MEVProtector} from "../src/security/MEVProtector.sol";

contract DeployQuantumSystem is Script {
    function run() external {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");
        
        vm.startBroadcast(deployerPrivateKey);

        // Deploy core components
        FlashLoanEngine flashLoanEngine = new FlashLoanEngine();
        console.log("FlashLoanEngine deployed at:", address(flashLoanEngine));

        RiskEngine riskEngine = new RiskEngine();
        console.log("RiskEngine deployed at:", address(riskEngine));

        // Deploy main arbitrage contract
        QuantumArbitrage quantum = new QuantumArbitrage(
            address(flashLoanEngine),
            address(riskEngine)
        );
        console.log("QuantumArbitrage deployed at:", address(quantum));

        // Deploy cross-chain router
        CrossChainRouter crossChainRouter = new CrossChainRouter();
        console.log("CrossChainRouter deployed at:", address(crossChainRouter));

        // Deploy MEV protector
        MEVProtector mevProtector = new MEVProtector();
        console.log("MEVProtector deployed at:", address(mevProtector));

        // Authorize QuantumArbitrage in FlashLoanEngine
        flashLoanEngine.setAuthorizedCaller(address(quantum), true);

        // Authorize QuantumArbitrage in CrossChainRouter
        crossChainRouter.setAuthorizedExecutor(address(quantum), true);

        vm.stopBroadcast();

        console.log("=== Quantum Arbitrage System Deployed Successfully ===");
    }
}

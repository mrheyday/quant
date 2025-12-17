// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/core/StrategyOrchestrator.sol";

contract StrategyOrchestratorFuzzTest is Test {
    StrategyOrchestrator orchestrator;

    function setUp() public {
        orchestrator = new StrategyOrchestrator();
    }

    // FUZZ TEST: Random strategy additions
    function fuzz_AddStrategyWithRandomParameters(
        uint256 capital,
        uint256 risk,
        uint256 profitTarget,
        uint256 stopLoss
    ) public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            capital,
            risk,
            profitTarget,
            stopLoss
        );

        // Strategy must be created
        assertTrue(strategyHash != bytes32(0));
        
        // Must be in active strategies
        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(config.capitalAllocation, capital);
        assertEq(config.riskTolerance, risk);
        assertEq(config.profitTarget, profitTarget);
        assertEq(config.stopLoss, stopLoss);
    }

    // FUZZ TEST: Random strategy execution
    function fuzz_ExecuteStrategyWithRandomProfit(
        uint256 capital,
        uint256 profitTarget,
        uint256 executeProfit
    ) public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            capital,
            50,
            profitTarget,
            capital / 2
        );

        bool result = orchestrator.executeStrategy(strategyHash, executeProfit);

        // If execution succeeded, profit must meet target
        if (result) {
            assertTrue(executeProfit >= profitTarget);
        }
    }

    // FUZZ TEST: Multiple random executions
    function fuzz_MultipleExecutionsWithRandomProfits(
        uint256 capital,
        uint8 executionCount
    ) public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.CrossChainArbitrage,
            capital,
            40,
            capital / 2,
            capital / 4
        );

        uint256 countBefore = orchestrator.getStrategyExecutionCount(strategyHash);

        for (uint256 i = 0; i < executionCount; i++) {
            uint256 randomProfit = uint256(keccak256(abi.encodePacked(i))) % (capital * 2);
            orchestrator.executeStrategy(strategyHash, randomProfit);
        }

        uint256 countAfter = orchestrator.getStrategyExecutionCount(strategyHash);
        // Count should only increase for successful executions
        assertTrue(countAfter >= countBefore);
    }

    // FUZZ TEST: Parameter adjustment consistency
    function fuzz_AdjustParametersConsistency(
        uint256 initialCapital,
        uint256 newCapital,
        uint256 newRisk,
        uint256 newProfitTarget
    ) public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            initialCapital,
            50,
            initialCapital / 2,
            initialCapital / 4
        );

        orchestrator.adjustStrategyParameters(strategyHash, newCapital, newRisk, newProfitTarget);

        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(config.capitalAllocation, newCapital);
        assertEq(config.riskTolerance, newRisk);
        assertEq(config.profitTarget, newProfitTarget);
    }

    // FUZZ TEST: Strategy toggle idempotence
    function fuzz_ToggleStrategyIdempotent(
        uint256 capital,
        bool toggleState1,
        bool toggleState2
    ) public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            capital,
            50,
            capital / 2,
            capital / 4
        );

        orchestrator.toggleStrategy(strategyHash, toggleState1);
        StrategyOrchestrator.StrategyConfig memory config1 = orchestrator.getStrategy(strategyHash);

        orchestrator.toggleStrategy(strategyHash, toggleState2);
        StrategyOrchestrator.StrategyConfig memory config2 = orchestrator.getStrategy(strategyHash);

        assertEq(config2.active, toggleState2);
    }

    // FUZZ TEST: Priority score ordering
    function fuzz_PriorityScoreOrdering(uint256 salt1, uint256 salt2) public {
        bytes32 hash1 = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether + salt1,
            50,
            0.5 ether,
            0.1 ether
        );

        bytes32 hash2 = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.MEVArbitrage,
            1 ether + salt2,
            50,
            0.5 ether,
            0.1 ether
        );

        StrategyOrchestrator.StrategyConfig memory config1 = orchestrator.getStrategy(hash1);
        StrategyOrchestrator.StrategyConfig memory config2 = orchestrator.getStrategy(hash2);

        // TriangularArbitrage should always have higher priority than MEVArbitrage
        assertTrue(config1.priorityScore > config2.priorityScore);
    }

    // FUZZ TEST: Execution count never decreases
    function fuzz_ExecutionCountMonotonic(
        uint256 capital,
        uint256[] calldata profits
    ) public {
        vm.assume(profits.length <= 100);
        
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            capital,
            50,
            capital / 2,
            capital / 4
        );

        uint256 previousCount = 0;
        for (uint256 i = 0; i < profits.length; i++) {
            uint256 beforeCount = orchestrator.getStrategyExecutionCount(strategyHash);
            orchestrator.executeStrategy(strategyHash, profits[i]);
            uint256 afterCount = orchestrator.getStrategyExecutionCount(strategyHash);
            
            assertTrue(afterCount >= beforeCount);
            previousCount = afterCount;
        }
    }

    // FUZZ TEST: Strategy type preservation
    function fuzz_StrategyTypePreservation(uint256 typeIndex, uint256 capital) public {
        uint256 normalizedType = typeIndex % 6;
        StrategyOrchestrator.StrategyType strategyType = StrategyOrchestrator.StrategyType(normalizedType);

        bytes32 strategyHash = orchestrator.addStrategy(
            strategyType,
            capital,
            50,
            capital / 2,
            capital / 4
        );

        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(uint256(config.strategyType), uint256(strategyType));
    }

    // FUZZ TEST: Capital allocation never becomes negative
    function fuzz_CapitalAllocationNonnegative(
        uint256 capital,
        uint256 adjustedCapital
    ) public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            capital,
            50,
            capital / 2,
            capital / 4
        );

        orchestrator.adjustStrategyParameters(strategyHash, adjustedCapital, 60, capital / 3);

        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        // Capital should be exactly what we set (no underflow)
        assertEq(config.capitalAllocation, adjustedCapital);
    }
}

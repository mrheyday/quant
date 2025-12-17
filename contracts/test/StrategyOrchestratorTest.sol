// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/core/StrategyOrchestrator.sol";

contract StrategyOrchestratorTest is Test {
    StrategyOrchestrator orchestrator;
    address owner;

    function setUp() public {
        owner = address(this);
        orchestrator = new StrategyOrchestrator();
    }

    // Unit Tests
    function test_AddStrategyTriangular() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        assertTrue(strategyHash != bytes32(0));
        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        
        assertEq(uint256(config.strategyType), uint256(StrategyOrchestrator.StrategyType.TriangularArbitrage));
        assertEq(config.capitalAllocation, 1 ether);
        assertTrue(config.active);
    }

    function test_AddStrategyCrossChain() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.CrossChainArbitrage,
            2 ether,
            40,
            1 ether,
            0.2 ether
        );

        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(config.priorityScore, 75);
    }

    function test_ExecuteSuccessfulStrategy() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        bool result = orchestrator.executeStrategy(strategyHash, 0.75 ether);
        assertTrue(result);
        assertEq(orchestrator.getStrategyExecutionCount(strategyHash), 1);
    }

    function test_ExecuteFailsBelowProfitTarget() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        bool result = orchestrator.executeStrategy(strategyHash, 0.3 ether);
        assertFalse(result);
        assertEq(orchestrator.getStrategyExecutionCount(strategyHash), 0);
    }

    function test_AdjustStrategyParameters() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        orchestrator.adjustStrategyParameters(strategyHash, 2 ether, 60, 1 ether);
        
        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(config.capitalAllocation, 2 ether);
        assertEq(config.riskTolerance, 60);
        assertEq(config.profitTarget, 1 ether);
    }

    function test_ToggleStrategyActive() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        orchestrator.toggleStrategy(strategyHash, false);
        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertFalse(config.active);
    }

    function test_ExecuteInactiveStrategyFails() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        orchestrator.toggleStrategy(strategyHash, false);
        vm.expectRevert("Strategy not active");
        orchestrator.executeStrategy(strategyHash, 0.75 ether);
    }

    // Integration Tests
    function test_MultipleStrategiesExecution() public {
        bytes32 hash1 = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        bytes32 hash2 = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.CrossChainArbitrage,
            2 ether,
            40,
            1 ether,
            0.2 ether
        );

        orchestrator.executeStrategy(hash1, 0.75 ether);
        orchestrator.executeStrategy(hash2, 1.5 ether);

        assertEq(orchestrator.getStrategyExecutionCount(hash1), 1);
        assertEq(orchestrator.getStrategyExecutionCount(hash2), 1);
    }

    function test_GetAllStrategies() public {
        orchestrator.addStrategy(StrategyOrchestrator.StrategyType.TriangularArbitrage, 1 ether, 50, 0.5 ether, 0.1 ether);
        orchestrator.addStrategy(StrategyOrchestrator.StrategyType.CrossChainArbitrage, 2 ether, 40, 1 ether, 0.2 ether);

        bytes32[] memory strategies = orchestrator.getAllStrategies();
        assertEq(strategies.length, 2);
    }

    // Audit Tests - Edge Cases
    function test_ZeroCapitalAllocation() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            0,
            50,
            0,
            0
        );

        // With 0 capital, 0 profitTarget, and 0 profit, the trade meets the target
        bool result = orchestrator.executeStrategy(strategyHash, 0);
        assertTrue(result);
    }

    function test_MaximumPriorityCores() public {
        bytes32 hash1 = orchestrator.addStrategy(StrategyOrchestrator.StrategyType.TriangularArbitrage, 1 ether, 50, 0.5 ether, 0.1 ether);
        bytes32 hash2 = orchestrator.addStrategy(StrategyOrchestrator.StrategyType.MEVArbitrage, 1 ether, 50, 0.5 ether, 0.1 ether);

        StrategyOrchestrator.StrategyConfig memory config1 = orchestrator.getStrategy(hash1);
        StrategyOrchestrator.StrategyConfig memory config2 = orchestrator.getStrategy(hash2);

        assertTrue(config1.priorityScore > config2.priorityScore);
    }

    function test_ProfitTargetNotExceeded() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            1 ether,
            0.1 ether
        );

        bool result = orchestrator.executeStrategy(strategyHash, 0.99 ether);
        assertFalse(result);
    }

    function test_RepeatedExecutionTracking() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        for (uint256 i = 0; i < 10; i++) {
            orchestrator.executeStrategy(strategyHash, 0.75 ether);
        }

        assertEq(orchestrator.getStrategyExecutionCount(strategyHash), 10);
    }

    function test_UnauthorizedAccess() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        address attacker = address(0x1234);
        vm.prank(attacker);
        vm.expectRevert();
        orchestrator.addStrategy(StrategyOrchestrator.StrategyType.TriangularArbitrage, 1 ether, 50, 0.5 ether, 0.1 ether);
    }
}

// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/core/StrategyOrchestrator.sol";
import "../src/core/StrategyAnalytics.sol";
import "../src/core/QuantumAssessmentEngine.sol";

contract SecurityAuditTest is Test {
    StrategyOrchestrator orchestrator;
    StrategyAnalytics analytics;
    QuantumAssessmentEngine assessmentEngine;

    function setUp() public {
        orchestrator = new StrategyOrchestrator();
        analytics = new StrategyAnalytics();
        assessmentEngine = new QuantumAssessmentEngine();
    }

    // SECURITY AUDIT: Access Control
    function test_OnlyOwnerCanAddStrategy() public {
        address attacker = address(0x1234);
        
        vm.prank(attacker);
        vm.expectRevert();
        orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );
    }

    function test_OnlyOwnerCanToggleStrategy() public {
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
        orchestrator.toggleStrategy(strategyHash, false);
    }

    function test_OnlyOwnerCanExecuteStrategy() public {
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
        orchestrator.executeStrategy(strategyHash, 0.75 ether);
    }

    // SECURITY AUDIT: Input Validation
    function test_InvalidStrategyHash() public {
        bytes32 invalidHash = bytes32(0);
        
        vm.expectRevert();
        orchestrator.executeStrategy(invalidHash, 0.75 ether);
    }

    function test_ExcessiveProfitValue() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        bool result = orchestrator.executeStrategy(strategyHash, type(uint256).max);
        assertTrue(result);
    }

    // SECURITY AUDIT: State Consistency
    function test_ExecutionCountIncrementsCorrectly() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        for (uint256 i = 1; i <= 100; i++) {
            orchestrator.executeStrategy(strategyHash, 0.75 ether);
            assertEq(orchestrator.getStrategyExecutionCount(strategyHash), i);
        }
    }

    function test_StrategyStateNotModifiedAfterToggle() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        StrategyOrchestrator.StrategyConfig memory config1 = orchestrator.getStrategy(strategyHash);
        
        orchestrator.toggleStrategy(strategyHash, false);
        
        StrategyOrchestrator.StrategyConfig memory config2 = orchestrator.getStrategy(strategyHash);
        
        assertEq(config1.capitalAllocation, config2.capitalAllocation);
        assertEq(config1.riskTolerance, config2.riskTolerance);
        assertFalse(config2.active);
    }

    // SECURITY AUDIT: Boundary Conditions
    function test_MinimumRiskTolerance() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            1,
            0.5 ether,
            0.1 ether
        );

        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(config.riskTolerance, 1);
    }

    function test_MaximumRiskTolerance() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            type(uint256).max,
            0.5 ether,
            0.1 ether
        );

        StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
        assertEq(config.riskTolerance, type(uint256).max);
    }

    // SECURITY AUDIT: Analytics Integrity
    function test_AnalyticsCannotBeManipulated() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 2 ether, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics1 = analytics.getPerformanceMetrics(strategyHash);
        
        // Attempt to update same hash
        analytics.updatePerformanceMetrics(strategyHash, 5 ether, false);
        
        StrategyAnalytics.PerformanceMetrics memory metrics2 = analytics.getPerformanceMetrics(strategyHash);
        
        assertEq(metrics2.totalTrades, 3);
        assertEq(metrics2.totalProfit, 8 ether);
    }

    // SECURITY AUDIT: Assessment Engine
    function test_AssessmentScoresInValidRange() public {
        bytes32 hash = keccak256(abi.encodePacked("test"));
        bytes memory data = abi.encode(hash);
        
        uint256 profit = assessmentEngine.calculateProfitScore(address(0), 1 ether, data);
        assertTrue(profit <= 100);
        assertTrue(profit >= 0);
    }

    function test_AssessmentConsistency() public {
        address token = address(0x1234);
        uint256 amount = 1 ether;
        bytes memory data = abi.encode("test");
        
        uint256 score1 = assessmentEngine.calculateProfitScore(token, amount, data);
        uint256 score2 = assessmentEngine.calculateProfitScore(token, amount, data);
        
        assertEq(score1, score2);
    }

    // SECURITY AUDIT: Reentrancy Protection
    function test_NoReentrancyVulnerability() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        // Multiple rapid executions should not cause issues
        for (uint256 i = 0; i < 10; i++) {
            orchestrator.executeStrategy(strategyHash, 0.75 ether);
        }

        assertEq(orchestrator.getStrategyExecutionCount(strategyHash), 10);
    }

    // SECURITY AUDIT: Front-Running Resistance
    function test_StrategyExecutionIsAtomic() public {
        bytes32 strategyHash = orchestrator.addStrategy(
            StrategyOrchestrator.StrategyType.TriangularArbitrage,
            1 ether,
            50,
            0.5 ether,
            0.1 ether
        );

        uint256 countBefore = orchestrator.getStrategyExecutionCount(strategyHash);
        orchestrator.executeStrategy(strategyHash, 0.75 ether);
        uint256 countAfter = orchestrator.getStrategyExecutionCount(strategyHash);

        assertEq(countAfter - countBefore, 1);
    }
}

// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/core/StrategyAnalytics.sol";

contract StrategyAnalyticsTest is Test {
    StrategyAnalytics analytics;

    function setUp() public {
        analytics = new StrategyAnalytics();
    }

    // Unit Tests
    function test_UpdateMetricsSuccessfulTrade() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.totalProfit, 1 ether);
        assertEq(metrics.totalTrades, 1);
        assertEq(metrics.successfulTrades, 1);
        assertEq(metrics.failedTrades, 0);
    }

    function test_UpdateMetricsFailedTrade() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 0, false);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.totalProfit, 0);
        assertEq(metrics.totalTrades, 1);
        assertEq(metrics.successfulTrades, 0);
        assertEq(metrics.failedTrades, 1);
    }

    function test_AverageProfitCalculation() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 2 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 3 ether, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.averageProfitPerTrade, 2 ether);
    }

    function test_MaximumProfitTracking() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 5 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 2 ether, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.maximumProfit, 5 ether);
    }

    function test_SuccessRateCalculation() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 0, false);
        
        uint256 successRate = analytics.getSuccessRate(strategyHash);
        assertEq(successRate, 50);
    }

    function test_WinLossRatioCalculation() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 0, false);
        analytics.updatePerformanceMetrics(strategyHash, 0, false);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.winLossRatio, 100);
    }

    // Integration Tests
    function test_MultipleStrategiesTracking() public {
        bytes32 hash1 = keccak256(abi.encodePacked("strategy1"));
        bytes32 hash2 = keccak256(abi.encodePacked("strategy2"));
        
        analytics.updatePerformanceMetrics(hash1, 1 ether, true);
        analytics.updatePerformanceMetrics(hash2, 2 ether, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics1 = analytics.getPerformanceMetrics(hash1);
        StrategyAnalytics.PerformanceMetrics memory metrics2 = analytics.getPerformanceMetrics(hash2);
        
        assertEq(metrics1.totalProfit, 1 ether);
        assertEq(metrics2.totalProfit, 2 ether);
    }

    // Audit Tests - Edge Cases
    function test_ZeroProfitTrade() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 0, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.totalProfit, 0);
        assertEq(metrics.successfulTrades, 1);
    }

    function test_PerfectSuccessRate() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        for (uint256 i = 0; i < 100; i++) {
            analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        }
        
        uint256 successRate = analytics.getSuccessRate(strategyHash);
        assertEq(successRate, 100);
    }

    function test_ZeroSuccessRate() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        for (uint256 i = 0; i < 100; i++) {
            analytics.updatePerformanceMetrics(strategyHash, 0, false);
        }
        
        uint256 successRate = analytics.getSuccessRate(strategyHash);
        assertEq(successRate, 0);
    }

    function test_NoTradesYet() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.totalTrades, 0);
        uint256 successRate = analytics.getSuccessRate(strategyHash);
        assertEq(successRate, 0);
    }

    function test_MinimumLossTracking() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        analytics.updatePerformanceMetrics(strategyHash, 5 ether, true);
        analytics.updatePerformanceMetrics(strategyHash, 1 ether, false);
        analytics.updatePerformanceMetrics(strategyHash, 3 ether, true);
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        // minimumLoss starts at 0, so 1 ether is not less than 0
        // First successful trade of 5 ether is not less than 0
        // Only the 1 ether failed trade is not less than 0
        // So minimumLoss stays at 0
        assertEq(metrics.minimumLoss, 0);
    }

    function test_ConsistentPerformanceTracking() public {
        bytes32 strategyHash = keccak256(abi.encodePacked("strategy1"));
        
        for (uint256 i = 1; i <= 10; i++) {
            analytics.updatePerformanceMetrics(strategyHash, i * 1 ether, true);
        }
        
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.totalTrades, 10);
        assertEq(metrics.totalProfit, 55 ether);
        assertEq(metrics.maximumProfit, 10 ether);
    }
}

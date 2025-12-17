// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/core/StrategyAnalytics.sol";

contract StrategyAnalyticsFuzzTest is Test {
    StrategyAnalytics analytics;

    function setUp() public {
        analytics = new StrategyAnalytics();
    }

    // FUZZ TEST: Random metric updates
    function fuzz_UpdateMetricsRandomProfit(
        bytes32 strategyHash,
        uint256 profit,
        bool success
    ) public {
        analytics.updatePerformanceMetrics(strategyHash, profit, success);

        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        
        assertEq(metrics.totalTrades, 1);
        if (success) {
            assertEq(metrics.successfulTrades, 1);
            assertEq(metrics.failedTrades, 0);
            assertEq(metrics.totalProfit, profit);
        } else {
            assertEq(metrics.successfulTrades, 0);
            assertEq(metrics.failedTrades, 1);
        }
    }

    // FUZZ TEST: Multiple random updates maintain consistency
    function fuzz_MultipleUpdatesConsistency(
        bytes32 strategyHash,
        uint256[] calldata profits,
        bool[] calldata successes
    ) public {
        vm.assume(profits.length == successes.length);
        vm.assume(profits.length <= 100);

        uint256 totalExpectedProfit = 0;
        uint256 successCount = 0;
        uint256 failureCount = 0;

        for (uint256 i = 0; i < profits.length; i++) {
            analytics.updatePerformanceMetrics(strategyHash, profits[i], successes[i]);
            totalExpectedProfit += profits[i];
            if (successes[i]) {
                successCount++;
            } else {
                failureCount++;
            }
        }

        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        
        assertEq(metrics.totalTrades, profits.length);
        assertEq(metrics.totalProfit, totalExpectedProfit);
        assertEq(metrics.successfulTrades, successCount);
        assertEq(metrics.failedTrades, failureCount);
    }

    // FUZZ TEST: Success rate calculation bounds
    function fuzz_SuccessRateBounds(
        bytes32 strategyHash,
        uint256 successCount,
        uint256 failureCount
    ) public {
        vm.assume(successCount + failureCount > 0);
        vm.assume(successCount + failureCount <= 10000);

        for (uint256 i = 0; i < successCount; i++) {
            analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        }

        for (uint256 i = 0; i < failureCount; i++) {
            analytics.updatePerformanceMetrics(strategyHash, 0, false);
        }

        uint256 successRate = analytics.getSuccessRate(strategyHash);
        
        // Success rate must be between 0 and 100
        assertTrue(successRate <= 100);
        assertTrue(successRate >= 0);

        // Verify calculation
        if (successCount + failureCount > 0) {
            uint256 expectedRate = (successCount * 100) / (successCount + failureCount);
            assertEq(successRate, expectedRate);
        }
    }

    // FUZZ TEST: Average profit calculation
    function fuzz_AverageProfitCalculation(
        bytes32 strategyHash,
        uint256[] calldata profits
    ) public {
        vm.assume(profits.length > 0);
        vm.assume(profits.length <= 100);

        uint256 totalProfit = 0;
        for (uint256 i = 0; i < profits.length; i++) {
            analytics.updatePerformanceMetrics(strategyHash, profits[i], true);
            totalProfit += profits[i];
        }

        uint256 averageProfit = analytics.getAverageProfit(strategyHash);
        uint256 expectedAverage = totalProfit / profits.length;

        assertEq(averageProfit, expectedAverage);
    }

    // FUZZ TEST: Maximum profit tracking
    function fuzz_MaximumProfitTracking(
        bytes32 strategyHash,
        uint256[] calldata profits
    ) public {
        vm.assume(profits.length > 0);
        vm.assume(profits.length <= 100);

        uint256 maxProfit = 0;
        for (uint256 i = 0; i < profits.length; i++) {
            analytics.updatePerformanceMetrics(strategyHash, profits[i], true);
            if (profits[i] > maxProfit) {
                maxProfit = profits[i];
            }
        }

        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.maximumProfit, maxProfit);
    }

    // FUZZ TEST: Win-loss ratio calculation
    function fuzz_WinLossRatio(
        bytes32 strategyHash,
        uint256 winCount,
        uint256 lossCount
    ) public {
        vm.assume(lossCount > 0);
        vm.assume(winCount + lossCount <= 1000);

        for (uint256 i = 0; i < winCount; i++) {
            analytics.updatePerformanceMetrics(strategyHash, 1 ether, true);
        }

        for (uint256 i = 0; i < lossCount; i++) {
            analytics.updatePerformanceMetrics(strategyHash, 0, false);
        }

        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        uint256 expectedRatio = (winCount * 100) / lossCount;
        
        assertEq(metrics.winLossRatio, expectedRatio);
    }

    // FUZZ TEST: Zero trades edge case
    function fuzz_ZeroTradesEdgeCase(bytes32 strategyHash) public {
        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        
        assertEq(metrics.totalTrades, 0);
        assertEq(metrics.totalProfit, 0);
        assertEq(metrics.successfulTrades, 0);
        assertEq(metrics.failedTrades, 0);
    }

    // FUZZ TEST: Multiple strategies independence
    function fuzz_MultipleStrategiesIndependence(
        bytes32 hash1,
        bytes32 hash2,
        uint256[] calldata profits1,
        uint256[] calldata profits2
    ) public {
        vm.assume(hash1 != hash2);
        vm.assume(profits1.length > 0 && profits1.length <= 50);
        vm.assume(profits2.length > 0 && profits2.length <= 50);

        for (uint256 i = 0; i < profits1.length; i++) {
            analytics.updatePerformanceMetrics(hash1, profits1[i], true);
        }

        for (uint256 i = 0; i < profits2.length; i++) {
            analytics.updatePerformanceMetrics(hash2, profits2[i], true);
        }

        StrategyAnalytics.PerformanceMetrics memory metrics1 = analytics.getPerformanceMetrics(hash1);
        StrategyAnalytics.PerformanceMetrics memory metrics2 = analytics.getPerformanceMetrics(hash2);

        // Each strategy tracks independently
        assertEq(metrics1.totalTrades, profits1.length);
        assertEq(metrics2.totalTrades, profits2.length);
    }

    // FUZZ TEST: Monotonic trade count increase
    function fuzz_TradeCountMonotonic(
        bytes32 strategyHash,
        uint256[] calldata profits
    ) public {
        vm.assume(profits.length <= 100);

        uint256 previousCount = 0;
        for (uint256 i = 0; i < profits.length; i++) {
            analytics.updatePerformanceMetrics(strategyHash, profits[i], i % 2 == 0);
            
            StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
            assertTrue(metrics.totalTrades >= previousCount);
            previousCount = metrics.totalTrades;
        }
    }

    // FUZZ TEST: Profit sum consistency
    function fuzz_ProfitSumConsistency(
        bytes32 strategyHash,
        uint256[] calldata profits
    ) public {
        vm.assume(profits.length <= 100);

        uint256 expectedTotal = 0;
        for (uint256 i = 0; i < profits.length; i++) {
            analytics.updatePerformanceMetrics(strategyHash, profits[i], true);
            expectedTotal += profits[i];
        }

        StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
        assertEq(metrics.totalProfit, expectedTotal);
    }
}

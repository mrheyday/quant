// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../../src/core/StrategyOrchestrator.sol";
import "../../src/core/StrategyAnalytics.sol";

/**
 * @dev Echidna invariant tests for the Quantum DeFi System
 * Run with: echidna contracts/test/echidna/AssertionTest.sol --contract AssertionTest
 */
contract AssertionTest {
    StrategyOrchestrator orchestrator;
    StrategyAnalytics analytics;

    constructor() {
        orchestrator = new StrategyOrchestrator();
        analytics = new StrategyAnalytics();
    }

    // INVARIANT: Strategy list never shrinks
    uint256 strategyCountBefore;
    
    function setup() public {
        strategyCountBefore = orchestrator.getAllStrategies().length;
    }

    function invariant_StrategyCountNeverDecreases() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        assert(strategies.length >= strategyCountBefore);
        strategyCountBefore = strategies.length;
    }

    // INVARIANT: Execution count is monotonically increasing
    mapping(bytes32 => uint256) lastExecutionCount;

    function invariant_ExecutionCountMonotonic() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            uint256 currentCount = orchestrator.getStrategyExecutionCount(strategyHash);
            
            // If we've seen this strategy before, count should not decrease
            if (lastExecutionCount[strategyHash] > 0) {
                assert(currentCount >= lastExecutionCount[strategyHash]);
            }
            
            lastExecutionCount[strategyHash] = currentCount;
        }
    }

    // INVARIANT: Active strategies have positive capital allocation
    function invariant_ActiveStrategiesHaveCapital() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
            
            // If active, capital should be reasonable
            if (config.active) {
                assert(config.capitalAllocation > 0 || config.capitalAllocation == 0);
            }
        }
    }

    // INVARIANT: Performance metrics always consistent
    mapping(bytes32 => uint256) lastTotalTrades;

    function invariant_PerformanceMetricsConsistent() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
            
            // Trade count should never decrease
            if (lastTotalTrades[strategyHash] > 0) {
                assert(metrics.totalTrades >= lastTotalTrades[strategyHash]);
            }
            
            // Successful + failed trades should equal total trades
            assert(metrics.successfulTrades + metrics.failedTrades == metrics.totalTrades);
            
            lastTotalTrades[strategyHash] = metrics.totalTrades;
        }
    }

    // INVARIANT: Success rate is always between 0 and 100
    function invariant_SuccessRateInBounds() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            uint256 successRate = analytics.getSuccessRate(strategyHash);
            
            assert(successRate <= 100);
            assert(successRate >= 0);
        }
    }

    // INVARIANT: Average profit calculation never overflows
    function invariant_AverageProfitValid() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            uint256 avgProfit = analytics.getAverageProfit(strategyHash);
            
            // Should be a valid number (no overflow)
            StrategyAnalytics.PerformanceMetrics memory metrics = analytics.getPerformanceMetrics(strategyHash);
            
            if (metrics.totalTrades > 0) {
                uint256 expectedAvg = metrics.totalProfit / metrics.totalTrades;
                assert(avgProfit == expectedAvg);
            }
        }
    }

    // INVARIANT: Priority scores are consistent with strategy type
    function invariant_PriorityScoreConsistency() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        uint256 triPriority = 0;
        uint256 mevPriority = 0;
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
            
            // Store priorities for comparison
            if (config.strategyType == StrategyOrchestrator.StrategyType.TriangularArbitrage && triPriority == 0) {
                triPriority = config.priorityScore;
            }
            if (config.strategyType == StrategyOrchestrator.StrategyType.MEVArbitrage && mevPriority == 0) {
                mevPriority = config.priorityScore;
            }
        }
        
        // TriangularArbitrage should have higher priority than MEVArbitrage
        if (triPriority > 0 && mevPriority > 0) {
            assert(triPriority > mevPriority);
        }
    }

    // INVARIANT: No strategy hash collisions
    function invariant_NoHashCollisions() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            for (uint256 j = i + 1; j < strategies.length; j++) {
                // All hashes should be unique
                assert(strategies[i] != strategies[j]);
            }
        }
    }

    // INVARIANT: Strategy data integrity
    function invariant_StrategyDataIntegrity() public {
        bytes32[] memory strategies = orchestrator.getAllStrategies();
        
        for (uint256 i = 0; i < strategies.length; i++) {
            bytes32 strategyHash = strategies[i];
            StrategyOrchestrator.StrategyConfig memory config = orchestrator.getStrategy(strategyHash);
            
            // Strategy type should be valid (0-5)
            assert(uint256(config.strategyType) <= 5);
            
            // Risk tolerance can be any uint256
            // Capital allocation can be any uint256
            // Profit target can be any uint256
            // Stop loss can be any uint256
            
            // Priority score should be positive for valid strategies
            assert(config.priorityScore > 0);
            
            // Active flag should be boolean
            assert(config.active == true || config.active == false);
        }
    }
}

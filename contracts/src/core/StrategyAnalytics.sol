// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract StrategyAnalytics {
    
    struct PerformanceMetrics {
        uint256 totalProfit;
        uint256 totalTrades;
        uint256 successfulTrades;
        uint256 failedTrades;
        uint256 averageProfitPerTrade;
        uint256 maximumProfit;
        uint256 minimumLoss;
        uint256 winLossRatio;
    }
    
    mapping(bytes32 => PerformanceMetrics) public strategyPerformance;
    
    event PerformanceUpdated(bytes32 indexed strategyHash, uint256 totalProfit, uint256 successRate);

    function updatePerformanceMetrics(
        bytes32 strategyHash,
        uint256 profit,
        bool success
    ) external {
        
        PerformanceMetrics storage metrics = strategyPerformance[strategyHash];
        
        metrics.totalProfit += profit;
        metrics.totalTrades++;
        
        if (success) {
            metrics.successfulTrades++;
        } else {
            metrics.failedTrades++;
        }
        
        // Update average
        metrics.averageProfitPerTrade = metrics.totalProfit / metrics.totalTrades;
        
        // Update max/min
        if (profit > metrics.maximumProfit) {
            metrics.maximumProfit = profit;
        }
        if (profit < metrics.minimumLoss) {
            metrics.minimumLoss = profit;
        }
        
        // Calculate win/loss ratio
        if (metrics.failedTrades > 0) {
            metrics.winLossRatio = (metrics.successfulTrades * 100) / metrics.failedTrades;
        }
        
        uint256 successRate = metrics.totalTrades > 0 ? 
            (metrics.successfulTrades * 100) / metrics.totalTrades : 0;
        
        emit PerformanceUpdated(strategyHash, metrics.totalProfit, successRate);
    }

    function getPerformanceMetrics(bytes32 strategyHash) 
        external view returns (PerformanceMetrics memory) {
        return strategyPerformance[strategyHash];
    }

    function getSuccessRate(bytes32 strategyHash) 
        external view returns (uint256) {
        PerformanceMetrics memory metrics = strategyPerformance[strategyHash];
        if (metrics.totalTrades == 0) return 0;
        return (metrics.successfulTrades * 100) / metrics.totalTrades;
    }

    function getAverageProfit(bytes32 strategyHash) 
        external view returns (uint256) {
        return strategyPerformance[strategyHash].averageProfitPerTrade;
    }
}

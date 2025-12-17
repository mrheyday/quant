// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract StrategyOrchestrator is Ownable {
    
    enum StrategyType {
        TriangularArbitrage,
        CrossChainArbitrage,
        StatisticalArbitrage,
        VolatilityArbitrage,
        LiquidityArbitrage,
        MEVArbitrage
    }
    
    struct StrategyConfig {
        StrategyType strategyType;
        uint256 capitalAllocation;
        uint256 riskTolerance;
        uint256 profitTarget;
        uint256 stopLoss;
        uint256 priorityScore;
        bool active;
    }
    
    mapping(bytes32 => StrategyConfig) public activeStrategies;
    mapping(bytes32 => uint256) public strategyExecutionCount;
    
    bytes32[] public strategyList;
    
    event StrategyExecuted(bytes32 indexed strategyHash, StrategyType strategyType, uint256 profit);
    event StrategyAdded(bytes32 indexed strategyHash, StrategyType strategyType);

    constructor() Ownable(msg.sender) {}

    function addStrategy(
        StrategyType strategyType,
        uint256 capital,
        uint256 risk,
        uint256 profitTarget,
        uint256 stopLoss
    ) external onlyOwner returns (bytes32 strategyHash) {
        
        strategyHash = keccak256(abi.encodePacked(
            strategyType,
            capital,
            risk,
            profitTarget,
            stopLoss,
            block.timestamp
        ));
        
        activeStrategies[strategyHash] = StrategyConfig({
            strategyType: strategyType,
            capitalAllocation: capital,
            riskTolerance: risk,
            profitTarget: profitTarget,
            stopLoss: stopLoss,
            priorityScore: calculatePriorityScore(strategyType),
            active: true
        });
        
        strategyList.push(strategyHash);
        
        emit StrategyAdded(strategyHash, strategyType);
        
        return strategyHash;
    }

    function calculatePriorityScore(StrategyType strategyType) internal pure returns (uint256) {
        if (strategyType == StrategyType.TriangularArbitrage) return 85;
        if (strategyType == StrategyType.CrossChainArbitrage) return 75;
        if (strategyType == StrategyType.StatisticalArbitrage) return 70;
        if (strategyType == StrategyType.VolatilityArbitrage) return 65;
        if (strategyType == StrategyType.LiquidityArbitrage) return 60;
        if (strategyType == StrategyType.MEVArbitrage) return 55;
        return 50;
    }

    function executeStrategy(bytes32 strategyHash, uint256 profit) external onlyOwner returns (bool) {
        
        require(activeStrategies[strategyHash].active, "Strategy not active");
        
        StrategyConfig storage config = activeStrategies[strategyHash];
        
        // Check profitability threshold
        if (profit < config.profitTarget) {
            return false;
        }
        
        strategyExecutionCount[strategyHash]++;
        
        emit StrategyExecuted(strategyHash, config.strategyType, profit);
        
        return true;
    }

    function adjustStrategyParameters(
        bytes32 strategyHash,
        uint256 newCapital,
        uint256 newRisk,
        uint256 newProfitTarget
    ) external onlyOwner {
        
        require(activeStrategies[strategyHash].active, "Strategy not active");
        
        StrategyConfig storage config = activeStrategies[strategyHash];
        config.capitalAllocation = newCapital;
        config.riskTolerance = newRisk;
        config.profitTarget = newProfitTarget;
    }

    function toggleStrategy(bytes32 strategyHash, bool active) external onlyOwner {
        activeStrategies[strategyHash].active = active;
    }

    function getStrategy(bytes32 strategyHash) external view returns (StrategyConfig memory) {
        return activeStrategies[strategyHash];
    }

    function getAllStrategies() external view returns (bytes32[] memory) {
        return strategyList;
    }

    function getStrategyExecutionCount(bytes32 strategyHash) external view returns (uint256) {
        return strategyExecutionCount[strategyHash];
    }
}

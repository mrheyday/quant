// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

contract MinimumCostExecutor is Ownable, ReentrancyGuard {
    
    struct GasOptimizationResult {
        uint256 estimatedGas;
        uint256 optimalGasPrice;
        uint256 totalCost;
        uint256 savings;
    }

    uint256 public maxCostPercentage = 10; // Max 10% of profit for costs
    uint256 public defaultPriorityFee = 2 gwei;
    
    mapping(address => uint256) public protocolFees; // Protocol => fee in basis points

    event TradeExecuted(address indexed executor, uint256 cost, uint256 savings);
    event GasPriceOptimized(uint256 baseFee, uint256 optimalPrice);

    error CostExceedsLimit(uint256 cost, uint256 maxAllowed);
    error ExecutionFailed();

    constructor() Ownable(msg.sender) {}

    function executeWithMinimumCost(
        address target,
        bytes memory tradeData,
        uint256 maxGasPrice,
        uint256 expectedProfit
    ) external onlyOwner nonReentrant returns (uint256 actualCost) {
        // Calculate optimal gas price
        uint256 optimalGasPrice = calculateOptimalGasPrice(maxGasPrice);
        
        // Estimate gas usage
        uint256 estimatedGas = gasleft();
        
        // Execute trade
        (bool success,) = target.call{gas: gasleft()}(tradeData);
        if (!success) revert ExecutionFailed();
        
        // Calculate actual cost
        uint256 gasUsed = estimatedGas - gasleft();
        uint256 gasCost = gasUsed * optimalGasPrice;
        uint256 protocolFee = calculateProtocolFees(target);
        
        actualCost = gasCost + protocolFee;
        
        // Verify cost is within limits
        uint256 maxAllowedCost = expectedProfit * maxCostPercentage / 100;
        if (actualCost > maxAllowedCost) {
            revert CostExceedsLimit(actualCost, maxAllowedCost);
        }
        
        emit TradeExecuted(msg.sender, actualCost, maxAllowedCost - actualCost);
    }

    function calculateOptimalGasPrice(uint256 maxGasPrice) public view returns (uint256) {
        uint256 baseFee = block.basefee;
        uint256 optimalTip = calculateOptimalPriorityFee();
        
        uint256 suggestedGasPrice = baseFee + optimalTip;
        
        // Don't exceed maximum while maintaining execution speed
        return suggestedGasPrice > maxGasPrice ? maxGasPrice : suggestedGasPrice;
    }

    function calculateOptimalPriorityFee() public view returns (uint256) {
        // Dynamic priority fee based on network conditions
        // In production, this would use historical data
        return defaultPriorityFee;
    }

    function calculateProtocolFees(address protocol) public view returns (uint256) {
        return protocolFees[protocol];
    }

    function estimateExecutionCost(
        uint256 estimatedGas,
        uint256 maxGasPrice
    ) external view returns (GasOptimizationResult memory result) {
        uint256 optimalGasPrice = calculateOptimalGasPrice(maxGasPrice);
        uint256 naiveGasCost = estimatedGas * maxGasPrice;
        uint256 optimizedGasCost = estimatedGas * optimalGasPrice;
        
        result = GasOptimizationResult({
            estimatedGas: estimatedGas,
            optimalGasPrice: optimalGasPrice,
            totalCost: optimizedGasCost,
            savings: naiveGasCost - optimizedGasCost
        });
    }

    function setMaxCostPercentage(uint256 _percentage) external onlyOwner {
        require(_percentage <= 50, "Max 50%");
        maxCostPercentage = _percentage;
    }

    function setProtocolFee(address protocol, uint256 fee) external onlyOwner {
        protocolFees[protocol] = fee;
    }

    function setDefaultPriorityFee(uint256 _fee) external onlyOwner {
        defaultPriorityFee = _fee;
    }
}

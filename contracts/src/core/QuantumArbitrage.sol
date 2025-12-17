// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

interface IFlashLoanEngine {
    function executeFlashLoanArbitrage(
        address[] memory path,
        uint256 amount,
        uint256 minProfit
    ) external returns (uint256 profit);
}

interface IRiskEngine {
    function assessTrade(address[] memory path, uint256 amount) external view returns (uint256 score);
}

contract QuantumArbitrage is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    IFlashLoanEngine public flashLoanEngine;
    IRiskEngine public riskEngine;
    
    uint256 public minRiskScore = 70;
    uint256 public totalExecutions;
    uint256 public totalProfit;
    
    mapping(address => bool) public authorizedExecutors;
    mapping(address => uint256) public executorProfits;

    event ArbitrageExecuted(
        address indexed executor,
        uint256 profit,
        uint256 timestamp,
        address[] path
    );
    event FlashLoanEngineUpdated(address indexed oldEngine, address indexed newEngine);
    event RiskEngineUpdated(address indexed oldEngine, address indexed newEngine);
    event ExecutorAuthorized(address indexed executor, bool authorized);
    event MinRiskScoreUpdated(uint256 oldScore, uint256 newScore);

    error UnauthorizedExecutor();
    error RiskTooHigh(uint256 score, uint256 required);
    error ProfitBelowMinimum(uint256 profit, uint256 minProfit);
    error InvalidPath();
    error ZeroAmount();

    modifier onlyAuthorized() {
        if (!authorizedExecutors[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedExecutor();
        }
        _;
    }

    constructor(
        address _flashLoanEngine,
        address _riskEngine
    ) Ownable(msg.sender) {
        flashLoanEngine = IFlashLoanEngine(_flashLoanEngine);
        riskEngine = IRiskEngine(_riskEngine);
        authorizedExecutors[msg.sender] = true;
    }

    function executeArbitrage(
        address[] memory path,
        uint256 amount,
        uint256 minProfit
    ) external onlyAuthorized nonReentrant returns (uint256 profit) {
        if (path.length < 2) revert InvalidPath();
        if (amount == 0) revert ZeroAmount();

        // Risk assessment
        uint256 riskScore = riskEngine.assessTrade(path, amount);
        if (riskScore < minRiskScore) {
            revert RiskTooHigh(riskScore, minRiskScore);
        }

        // Flash loan execution
        profit = flashLoanEngine.executeFlashLoanArbitrage(path, amount, minProfit);

        if (profit < minProfit) {
            revert ProfitBelowMinimum(profit, minProfit);
        }

        // Update statistics
        totalExecutions++;
        totalProfit += profit;
        executorProfits[msg.sender] += profit;

        emit ArbitrageExecuted(msg.sender, profit, block.timestamp, path);
    }

    function setFlashLoanEngine(address _flashLoanEngine) external onlyOwner {
        address oldEngine = address(flashLoanEngine);
        flashLoanEngine = IFlashLoanEngine(_flashLoanEngine);
        emit FlashLoanEngineUpdated(oldEngine, _flashLoanEngine);
    }

    function setRiskEngine(address _riskEngine) external onlyOwner {
        address oldEngine = address(riskEngine);
        riskEngine = IRiskEngine(_riskEngine);
        emit RiskEngineUpdated(oldEngine, _riskEngine);
    }

    function setAuthorizedExecutor(address executor, bool authorized) external onlyOwner {
        authorizedExecutors[executor] = authorized;
        emit ExecutorAuthorized(executor, authorized);
    }

    function setMinRiskScore(uint256 _minRiskScore) external onlyOwner {
        uint256 oldScore = minRiskScore;
        minRiskScore = _minRiskScore;
        emit MinRiskScoreUpdated(oldScore, _minRiskScore);
    }

    function getStats() external view returns (
        uint256 _totalExecutions,
        uint256 _totalProfit,
        uint256 _minRiskScore
    ) {
        return (totalExecutions, totalProfit, minRiskScore);
    }

    function rescueTokens(address token, uint256 amount) external onlyOwner {
        IERC20(token).safeTransfer(owner(), amount);
    }

    receive() external payable {}
}

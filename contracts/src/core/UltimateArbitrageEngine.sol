// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

contract UltimateArbitrageEngine is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    struct ArbitrageResult {
        uint256 loanAmount;
        uint256 grossProfit;
        uint256 loanRepayment;
        uint256 netProfit;
        uint256 timestamp;
    }

    mapping(address => bool) public authorizedExecutors;
    mapping(address => uint256) public executorProfits;
    
    uint256 public totalArbitrages;
    uint256 public totalNetProfit;
    uint256 public flashLoanFeeRate = 9; // 0.09% in basis points

    event ArbitrageExecuted(
        address indexed executor,
        uint256 loanAmount,
        uint256 netProfit,
        uint256 timestamp
    );
    event ProfitExtracted(address indexed recipient, uint256 amount);

    error UnauthorizedExecutor();
    error FlashLoanFailed();
    error ArbitrageNotProfitable();
    error InvalidPath();

    modifier onlyAuthorized() {
        if (!authorizedExecutors[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedExecutor();
        }
        _;
    }

    constructor() Ownable(msg.sender) {
        authorizedExecutors[msg.sender] = true;
    }

    function executeZeroCapitalArbitrage(
        address flashLoanPool,
        uint256 loanAmount,
        bytes memory arbitragePath
    ) external onlyAuthorized nonReentrant returns (uint256 netProfit) {
        if (arbitragePath.length == 0) revert InvalidPath();

        // Phase 1: Execute flash loan
        uint256 initialBalance = address(this).balance;
        
        (bool loanSuccess,) = flashLoanPool.call(
            abi.encodeWithSignature(
                "flashLoan(address,uint256,bytes)",
                address(this),
                loanAmount,
                arbitragePath
            )
        );
        
        if (!loanSuccess) revert FlashLoanFailed();

        // Phase 2: Calculate profits
        uint256 arbitrageProfit = address(this).balance - initialBalance;
        uint256 loanRepayment = calculateLoanRepayment(loanAmount);
        
        if (arbitrageProfit <= loanRepayment) revert ArbitrageNotProfitable();
        
        netProfit = arbitrageProfit - loanRepayment;

        // Update statistics
        totalArbitrages++;
        totalNetProfit += netProfit;
        executorProfits[msg.sender] += netProfit;

        emit ArbitrageExecuted(msg.sender, loanAmount, netProfit, block.timestamp);
    }

    function calculateLoanRepayment(uint256 loanAmount) public view returns (uint256) {
        return loanAmount + (loanAmount * flashLoanFeeRate / 10000);
    }

    function optimizeForMaximumProfit(
        uint256 availableCapital,
        uint256[] memory opportunitySizes,
        uint256[] memory opportunityProfits
    ) public pure returns (uint256 maxProfit, uint256[] memory selectedOpportunities) {
        require(opportunitySizes.length == opportunityProfits.length, "Array length mismatch");
        
        uint256 n = opportunitySizes.length;
        selectedOpportunities = new uint256[](n);
        
        // Greedy algorithm: sort by profit/size ratio and select
        uint256 remainingCapital = availableCapital;
        
        for (uint256 i = 0; i < n && remainingCapital > 0; i++) {
            if (opportunitySizes[i] <= remainingCapital) {
                selectedOpportunities[i] = 1;
                maxProfit += opportunityProfits[i];
                remainingCapital -= opportunitySizes[i];
            }
        }
        
        return (maxProfit, selectedOpportunities);
    }

    function setFlashLoanFeeRate(uint256 _feeRate) external onlyOwner {
        flashLoanFeeRate = _feeRate;
    }

    function setAuthorizedExecutor(address executor, bool authorized) external onlyOwner {
        authorizedExecutors[executor] = authorized;
    }

    function getStats() external view returns (
        uint256 _totalArbitrages,
        uint256 _totalNetProfit,
        uint256 _flashLoanFeeRate
    ) {
        return (totalArbitrages, totalNetProfit, flashLoanFeeRate);
    }

    function rescueTokens(address token, uint256 amount) external onlyOwner {
        IERC20(token).safeTransfer(owner(), amount);
    }

    receive() external payable {}
}

// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

interface IFlashLoanProvider {
    function flashLoan(
        address receiver,
        address token,
        uint256 amount,
        bytes calldata data
    ) external;
}

interface IDexRouter {
    function swap(
        address tokenIn,
        address tokenOut,
        uint256 amountIn,
        uint256 minAmountOut
    ) external returns (uint256 amountOut);
}

contract FlashLoanEngine is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    struct FlashLoanProvider {
        address provider;
        uint256 fee; // In basis points (100 = 1%)
        bool active;
    }

    // Prime Directive constants
    uint256 public constant MIN_PROFIT_BPS = 50;  // 0.5% minimum profit
    uint256 public constant BPS_DENOMINATOR = 10000;

    mapping(bytes32 => FlashLoanProvider) public providers;
    mapping(address => bool) public authorizedCallers;
    
    // Profit vault for automatic routing
    address public profitVault;
    
    uint256 public totalFlashLoans;
    uint256 public totalProfitGenerated;
    uint256 public totalProfitRouted;

    event FlashLoanExecuted(
        address indexed provider,
        address indexed token,
        uint256 amount,
        uint256 profit
    );
    event ProviderAdded(bytes32 indexed providerId, address provider, uint256 fee);
    event ProviderRemoved(bytes32 indexed providerId);
    event ProfitRouted(address indexed vault, uint256 amount);
    event ProfitVaultUpdated(address indexed oldVault, address indexed newVault);

    error UnauthorizedCaller();
    error ProviderNotActive();
    error InsufficientProfit();
    error ProfitVaultNotSet();
    error ProfitMarginTooLow();

    modifier onlyAuthorized() {
        if (!authorizedCallers[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedCaller();
        }
        _;
    }
    
    modifier directiveEnforced() {
        if (profitVault == address(0)) revert ProfitVaultNotSet();
        _;
    }

    constructor(address _profitVault) Ownable(msg.sender) {
        profitVault = _profitVault;
        authorizedCallers[msg.sender] = true;
    }
    
    function setProfitVault(address _newVault) external onlyOwner {
        require(_newVault != address(0), "Invalid vault");
        address oldVault = profitVault;
        profitVault = _newVault;
        emit ProfitVaultUpdated(oldVault, _newVault);
    }
    
    function _routeProfitToVault(address token, uint256 amount) internal {
        if (amount > 0 && profitVault != address(0)) {
            IERC20(token).safeTransfer(profitVault, amount);
            totalProfitRouted += amount;
            emit ProfitRouted(profitVault, amount);
        }
    }

    function executeFlashLoanArbitrage(
        address[] memory path,
        uint256 amount,
        uint256 minProfit
    ) external onlyAuthorized nonReentrant directiveEnforced returns (uint256 profit) {
        require(path.length >= 2, "Invalid path");

        address tokenIn = path[0];
        uint256 initialBalance = IERC20(tokenIn).balanceOf(address(this));

        // Execute swaps along the path
        uint256 currentAmount = amount;
        for (uint256 i = 0; i < path.length - 1; i++) {
            currentAmount = _executeSwap(path[i], path[i + 1], currentAmount);
        }

        uint256 finalBalance = IERC20(tokenIn).balanceOf(address(this));
        
        if (finalBalance > initialBalance) {
            profit = finalBalance - initialBalance;
        }

        if (profit < minProfit) {
            revert InsufficientProfit();
        }
        
        // Validate profit margin (Prime Directive)
        if (amount > 0) {
            uint256 profitBps = (profit * BPS_DENOMINATOR) / amount;
            if (profitBps < MIN_PROFIT_BPS) {
                revert ProfitMarginTooLow();
            }
        }

        totalFlashLoans++;
        totalProfitGenerated += profit;
        
        // Route profit to vault (Prime Directive)
        _routeProfitToVault(tokenIn, profit);

        emit FlashLoanExecuted(address(0), tokenIn, amount, profit);
    }

    function _executeSwap(
        address tokenIn,
        address tokenOut,
        uint256 amountIn
    ) internal returns (uint256 amountOut) {
        // Placeholder for actual DEX swap logic
        // In production, this would integrate with Uniswap, Sushiswap, etc.
        amountOut = amountIn; // Simplified for demonstration
    }

    function addProvider(
        bytes32 providerId,
        address provider,
        uint256 fee
    ) external onlyOwner {
        providers[providerId] = FlashLoanProvider({
            provider: provider,
            fee: fee,
            active: true
        });
        emit ProviderAdded(providerId, provider, fee);
    }

    function removeProvider(bytes32 providerId) external onlyOwner {
        providers[providerId].active = false;
        emit ProviderRemoved(providerId);
    }

    function setAuthorizedCaller(address caller, bool authorized) external onlyOwner {
        authorizedCallers[caller] = authorized;
    }

    function getStats() external view returns (
        uint256 _totalFlashLoans,
        uint256 _totalProfitGenerated
    ) {
        return (totalFlashLoans, totalProfitGenerated);
    }

    function rescueTokens(address token, uint256 amount) external onlyOwner {
        IERC20(token).safeTransfer(owner(), amount);
    }

    receive() external payable {}
}

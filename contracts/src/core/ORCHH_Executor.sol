// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../adapters/IFlashLender.sol";
import "../parser/ORCHH_DFA.sol";
import "../interpreter/ORCHH_Interpreter.sol";
import "../guards/ORCHH_Guards.sol";
import "../guards/ORCHH_BalanceGuard.sol";
import "./ORCHH_ASPRegistry.sol";

contract ORCHH_Executor {
    error NonceUsed();
    error InvalidProgram();
    error ExecutionFailed();
    error InsufficientProfit();
    error InvalidASP();
    error MaxLendersExceeded();
    error UnauthorizedCaller();

    uint256 public constant MAX_LENDERS = 6;
    uint256 public constant MIN_PROFIT_BPS = 50; // 0.5% minimum profit
    uint256 public constant MAX_GAS_RATIO_BPS = 300; // 3% max gas cost
    
    address public immutable profitVault;
    ORCHH_ASPRegistry public immutable aspRegistry;
    
    mapping(address => uint256) public nonces;
    mapping(address => uint256) public totalExecutions;
    mapping(address => uint256) public totalProfit;
    mapping(address => bool) public authorizedCallers;

    struct FlashPosition { 
        address lender; 
        address asset; 
        uint256 amount;
        uint256 fee;
    }
    FlashPosition[] internal positions;
    
    // Balance snapshots for atomic verification
    ORCHH_BalanceGuard.Snapshot[] internal balanceSnapshots;

    event ExecutionSuccess(address indexed executor, uint256 nonce, uint256 profit, uint256 gasUsed);
    event ProfitRouted(address indexed vault, uint256 amount);
    event FlashLoanBorrowed(address indexed lender, address asset, uint256 amount);
    event CallerAuthorized(address indexed caller, bool authorized);

    constructor(address _profitVault, address _aspRegistry) {
        profitVault = _profitVault;
        aspRegistry = ORCHH_ASPRegistry(_aspRegistry);
        authorizedCallers[msg.sender] = true;
    }
    
    modifier onlyAuthorized() {
        if (!authorizedCallers[msg.sender]) revert UnauthorizedCaller();
        _;
    }
    
    function setAuthorizedCaller(address caller, bool authorized) external onlyAuthorized {
        authorizedCallers[caller] = authorized;
        emit CallerAuthorized(caller, authorized);
    }

    function execute(bytes calldata program, uint256 nonce, bytes calldata signature) external returns (uint256 profit) {
        signature; // Reserved for future signature validation

        // Nonce validation
        if (nonces[msg.sender] != nonce) revert NonceUsed();
        nonces[msg.sender] = nonce + 1;

        // Validate program structure via DFA
        ORCHH_DFA.validate(program);

        // Capture initial state
        uint256 gasStart = gasleft();
        uint256 initialBalance = address(this).balance;

        // Execute with guards
        ORCHH_Guards.pre(msg.sender);
        ORCHH_Interpreter.execute(program, type(uint256).max);
        
        // Repay all flash loans (with fees)
        uint256 totalRepayment;
        for (uint256 i = 0; i < positions.length; i++) {
            uint256 repayAmount = positions[i].amount + positions[i].fee;
            totalRepayment += repayAmount;
            IFlashLender(positions[i].lender).flashRepay(positions[i].asset, repayAmount);
        }
        delete positions;
        
        // Verify balance snapshots unchanged (atomic check)
        for (uint256 i = 0; i < balanceSnapshots.length; i++) {
            ORCHH_BalanceGuard.assertUnchanged(balanceSnapshots[i], address(this));
        }
        delete balanceSnapshots;

        // Calculate profit and validate
        uint256 finalBalance = address(this).balance;
        if (finalBalance <= initialBalance) revert InsufficientProfit();
        profit = finalBalance - initialBalance;
        
        // Validate profit margin meets minimum threshold
        if (!ORCHH_Guards.validateProfitMargin(profit, totalRepayment, MIN_PROFIT_BPS)) {
            revert InsufficientProfit();
        }

        // Post-execution validation
        ORCHH_Guards.post(msg.sender, profit, MIN_PROFIT_BPS);

        // Route profit to vault
        if (profit > 0 && profitVault != address(0)) {
            (bool success, ) = profitVault.call{value: profit}("");
            if (success) {
                emit ProfitRouted(profitVault, profit);
            }
        }

        // Update metrics
        totalExecutions[msg.sender]++;
        totalProfit[msg.sender] += profit;

        emit ExecutionSuccess(msg.sender, nonce, profit, gasStart - gasleft());
    }
    
    /// @notice Borrow from a flash lender registered in the ASP registry
    /// @param aspKey The ASP registry key (0x20-0x3F range)
    /// @param asset The asset to borrow
    /// @param amount The amount to borrow
    /// @param data Callback data for the lender
    function borrowFromASP(uint8 aspKey, address asset, uint256 amount, bytes calldata data) external onlyAuthorized {
        if (positions.length >= MAX_LENDERS) revert MaxLendersExceeded();
        
        // Resolve lender from ASP registry
        address lender = aspRegistry.resolveForExec(aspKey);
        if (lender == address(0)) revert InvalidASP();
        
        // Snapshot balance before borrow
        balanceSnapshots.push(ORCHH_BalanceGuard.snapshot(asset, address(this)));
        
        // Record position
        positions.push(FlashPosition({
            lender: lender,
            asset: asset,
            amount: amount,
            fee: 0 // Fee calculated by lender
        }));
        
        // Execute flash borrow
        IFlashLender(lender).flashBorrow(asset, amount, data);
        
        emit FlashLoanBorrowed(lender, asset, amount);
    }
    
    /// @notice Direct borrow from a known lender address
    /// @param lender The flash lender address
    /// @param asset The asset to borrow
    /// @param amount The amount to borrow
    /// @param fee The expected fee
    /// @param data Callback data
    function borrowDirect(address lender, address asset, uint256 amount, uint256 fee, bytes calldata data) external onlyAuthorized {
        if (positions.length >= MAX_LENDERS) revert MaxLendersExceeded();
        
        // Snapshot balance
        balanceSnapshots.push(ORCHH_BalanceGuard.snapshot(asset, address(this)));
        
        // Record position with fee
        positions.push(FlashPosition({
            lender: lender,
            asset: asset,
            amount: amount,
            fee: fee
        }));
        
        IFlashLender(lender).flashBorrow(asset, amount, data);
        
        emit FlashLoanBorrowed(lender, asset, amount);
    }

    function getPositionsCount() external view returns (uint256) {
        return positions.length;
    }
    
    function getPosition(uint256 index) external view returns (address lender, address asset, uint256 amount, uint256 fee) {
        FlashPosition storage pos = positions[index];
        return (pos.lender, pos.asset, pos.amount, pos.fee);
    }
    
    function getTotalBorrowed() external view returns (uint256 total) {
        for (uint256 i = 0; i < positions.length; i++) {
            total += positions[i].amount;
        }
    }

    receive() external payable {}
}

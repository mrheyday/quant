// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../adapters/IFlashLender.sol";
import "../parser/ORCHH_DFA.sol";
import "../interpreter/ORCHH_Interpreter.sol";
import "../guards/ORCHH_Guards.sol";

contract ORCHH_Executor {
    error NonceUsed();
    error InvalidProgram();
    error ExecutionFailed();
    error InsufficientProfit();

    uint256 public constant MAX_LENDERS = 6;
    uint256 public constant MIN_PROFIT_BPS = 50; // 0.5% minimum profit
    
    address public immutable profitVault;
    mapping(address => uint256) public nonces;
    mapping(address => uint256) public totalExecutions;
    mapping(address => uint256) public totalProfit;

    struct FlashPosition { address lender; address asset; uint256 amount; }
    FlashPosition[] internal positions;

    event ExecutionSuccess(address indexed executor, uint256 nonce, uint256 profit, uint256 gasUsed);
    event ProfitRouted(address indexed vault, uint256 amount);

    constructor(address _profitVault) {
        profitVault = _profitVault;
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
        
        // Repay all flash loans
        for (uint256 i = 0; i < positions.length; i++) {
            IFlashLender(positions[i].lender).flashRepay(positions[i].asset, positions[i].amount);
        }
        delete positions;

        // Calculate profit and validate
        uint256 finalBalance = address(this).balance;
        if (finalBalance <= initialBalance) revert InsufficientProfit();
        profit = finalBalance - initialBalance;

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

    function getPositionsCount() external view returns (uint256) {
        return positions.length;
    }

    receive() external payable {}
}

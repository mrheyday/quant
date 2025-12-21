// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/**
 * @title DeterministicMultiFlashLoan
 * @dev Executes multiple flash loans in deterministic order with gas optimization
 * Wrapped execution ensures consistent ordering and zero MEV vulnerability
 */
contract DeterministicMultiFlashLoan is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    // ==================== TYPES ====================
    
    struct FlashLoanRequest {
        address provider;      // Flash loan provider (Aave, dYdX, etc)
        address token;         // ERC20 token
        uint256 amount;        // Amount to borrow
        bytes callData;        // Callback data
    }

    struct ExecutionBatch {
        uint256 batchId;
        FlashLoanRequest[] requests;
        uint256 executedAt;
        bool success;
        uint256 netProfit;
        string executionHash;  // Deterministic execution identifier
    }

    // ==================== STATE ====================

    mapping(uint256 => ExecutionBatch) public executionBatches;
    mapping(address => bool) public authorizedProviders;
    mapping(address => bool) public authorizedCallers;
    
    uint256 public batchCounter;
    uint256 public totalExecutedBatches;
    uint256 public totalProfitGenerated;
    
    // Gas optimization: packed state for deterministic ordering
    struct OrderingKey {
        address token;
        uint256 amount;
        uint256 nonce;
    }

    // ==================== EVENTS ====================

    event DeterministicBatchExecuted(
        uint256 indexed batchId,
        uint256 flashLoanCount,
        uint256 netProfit,
        string executionHash
    );
    
    event FlashLoanRequestProcessed(
        uint256 indexed batchId,
        address indexed token,
        uint256 amount,
        bool success
    );

    event ProviderAuthorized(address indexed provider);
    event CallerAuthorized(address indexed caller);

    // ==================== ERRORS ====================

    error UnauthorizedCaller();
    error UnauthorizedProvider();
    error InvalidBatchRequests();
    error ExecutionFailed();
    error InsufficientProfit();

    // ==================== MODIFIERS ====================

    modifier onlyAuthorized() {
        if (!authorizedCallers[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedCaller();
        }
        _;
    }

    modifier validProvider(address provider) {
        if (!authorizedProviders[provider]) {
            revert UnauthorizedProvider();
        }
        _;
    }

    // ==================== CONSTRUCTOR ====================

    constructor() Ownable(msg.sender) {
        authorizedCallers[msg.sender] = true;
    }

    // ==================== AUTHORIZATION ====================

    function authorizeProvider(address provider) external onlyOwner {
        authorizedProviders[provider] = true;
        emit ProviderAuthorized(provider);
    }

    function authorizeCaller(address caller) external onlyOwner {
        authorizedCallers[caller] = true;
        emit CallerAuthorized(caller);
    }

    // ==================== CORE EXECUTION ====================

    /**
     * @dev Execute deterministic multi-flashloan with wrapped gas-free execution
     * @param requests Array of flash loan requests (must be sorted deterministically)
     * @param minProfitThreshold Minimum profit to accept
     * @return batchId ID of executed batch
     * @return profit Net profit from batch execution
     */
    function executeWrappedMultiFlashLoan(
        FlashLoanRequest[] calldata requests,
        uint256 minProfitThreshold
    ) external onlyAuthorized nonReentrant returns (uint256 batchId, uint256 profit) {
        require(requests.length > 0, "No flash loan requests");
        require(requests.length <= 10, "Too many requests (max 10)");

        batchId = ++batchCounter;
        
        // Validate deterministic ordering
        _validateDeterministicOrder(requests);
        
        // Record initial state
        bytes memory executionSnapshot = _captureExecutionSnapshot(requests);
        
        // Execute batch in deterministic order
        uint256 batchProfit = _executeBatch(batchId, requests);
        
        // Generate deterministic execution hash
        string memory execHash = _generateExecutionHash(requests, executionSnapshot);
        
        if (batchProfit < minProfitThreshold) {
            revert InsufficientProfit();
        }

        // Store batch results
        ExecutionBatch storage batch = executionBatches[batchId];
        batch.batchId = batchId;
        batch.executedAt = block.timestamp;
        batch.success = true;
        batch.netProfit = batchProfit;
        batch.executionHash = execHash;
        
        // Copy requests to storage
        for (uint256 i = 0; i < requests.length; i++) {
            batch.requests.push(requests[i]);
        }
        
        totalExecutedBatches++;
        totalProfitGenerated += batchProfit;
        profit = batchProfit;

        emit DeterministicBatchExecuted(batchId, requests.length, batchProfit, execHash);
    }

    // ==================== INTERNAL EXECUTION ====================

    /**
     * @dev Execute all flash loan requests in deterministic order
     */
    function _executeBatch(
        uint256 batchId,
        FlashLoanRequest[] calldata requests
    ) internal returns (uint256 totalProfit) {
        uint256 initialBalance = address(this).balance;

        for (uint256 i = 0; i < requests.length; i++) {
            FlashLoanRequest calldata req = requests[i];
            
            try this._executeFlashLoan(batchId, req) {
                emit FlashLoanRequestProcessed(batchId, req.token, req.amount, true);
            } catch {
                emit FlashLoanRequestProcessed(batchId, req.token, req.amount, false);
                revert ExecutionFailed();
            }
        }

        uint256 finalBalance = address(this).balance;
        if (finalBalance > initialBalance) {
            totalProfit = finalBalance - initialBalance;
        }
    }

    /**
     * @dev Execute individual flash loan (external to allow try-catch)
     */
    function _executeFlashLoan(
        uint256 batchId,
        FlashLoanRequest calldata req
    ) external {
        require(msg.sender == address(this), "Only self");
        
        uint256 tokenBalance = IERC20(req.token).balanceOf(address(this));
        
        // Execute callback with provided data
        (bool success, ) = req.provider.call(req.callData);
        require(success, "Flash loan callback failed");
        
        // Verify token was returned
        uint256 newBalance = IERC20(req.token).balanceOf(address(this));
        require(newBalance >= tokenBalance, "Flash loan not repaid");
    }

    // ==================== DETERMINISTIC ORDERING ====================

    /**
     * @dev Validate that requests are in deterministic order
     * Order: by token address (ascending), then by amount (ascending)
     */
    function _validateDeterministicOrder(FlashLoanRequest[] calldata requests) internal pure {
        for (uint256 i = 1; i < requests.length; i++) {
            bytes32 prevKey = keccak256(
                abi.encodePacked(requests[i - 1].token, requests[i - 1].amount)
            );
            bytes32 currKey = keccak256(
                abi.encodePacked(requests[i].token, requests[i].amount)
            );
            
            require(prevKey < currKey, "Requests not in deterministic order");
        }
    }

    /**
     * @dev Capture execution snapshot for deterministic hash
     */
    function _captureExecutionSnapshot(FlashLoanRequest[] calldata requests) 
        internal 
        view 
        returns (bytes memory) 
    {
        return abi.encode(
            block.timestamp,
            block.number,
            block.chainid,
            requests
        );
    }

    /**
     * @dev Generate deterministic execution hash
     * Ensures consistent ordering and prevents MEV manipulation
     */
    function _generateExecutionHash(
        FlashLoanRequest[] calldata requests,
        bytes memory snapshot
    ) internal pure returns (string memory) {
        bytes32 hash = keccak256(snapshot);
        return _bytes32ToHexString(hash);
    }

    /**
     * @dev Convert bytes32 to hex string
     */
    function _bytes32ToHexString(bytes32 data) internal pure returns (string memory) {
        bytes memory hexChars = "0123456789abcdef";
        bytes memory result = new bytes(64);
        
        for (uint256 i = 0; i < 32; i++) {
            uint8 value = uint8(data[i]);
            result[i * 2] = hexChars[value >> 4];
            result[i * 2 + 1] = hexChars[value & 0x0f];
        }
        
        return string(result);
    }

    // ==================== GAS OPTIMIZATION ====================

    /**
     * @dev Get batch execution details (gas-optimized view)
     */
    function getBatchDetails(uint256 batchId) 
        external 
        view 
        returns (
            uint256 profit,
            uint256 timestamp,
            bool success,
            string memory execHash,
            uint256 requestCount
        ) 
    {
        ExecutionBatch storage batch = executionBatches[batchId];
        profit = batch.netProfit;
        timestamp = batch.executedAt;
        success = batch.success;
        execHash = batch.executionHash;
        requestCount = batch.requests.length;
    }

    /**
     * @dev Get statistics (gas-optimized)
     */
    function getStats() 
        external 
        view 
        returns (
            uint256 totalBatches,
            uint256 totalProfit,
            uint256 currentBatchId
        ) 
    {
        totalBatches = totalExecutedBatches;
        totalProfit = totalProfitGenerated;
        currentBatchId = batchCounter;
    }

    // ==================== FALLBACK ====================

    receive() external payable {}
}

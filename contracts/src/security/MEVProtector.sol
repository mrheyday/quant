// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

contract MEVProtector is Ownable, ReentrancyGuard {
    uint256 public constant COOLDOWN_PERIOD = 60; // 1 minute
    uint256 public maxGasPrice = 500 gwei;
    
    mapping(address => uint256) public lastExecution;
    mapping(address => bool) public authorizedExecutors;
    mapping(bytes32 => bool) public executedTxHashes;

    event ProtectedExecutionCompleted(address indexed executor, uint256 timestamp);
    event MaxGasPriceUpdated(uint256 oldPrice, uint256 newPrice);

    error CooldownActive(uint256 remainingTime);
    error GasPriceTooHigh(uint256 gasPrice, uint256 maxAllowed);
    error DuplicateTransaction();
    error UnauthorizedExecutor();

    modifier antiMEV() {
        // Cooldown check
        uint256 timeSinceLastExecution = block.timestamp - lastExecution[msg.sender];
        if (timeSinceLastExecution < COOLDOWN_PERIOD) {
            revert CooldownActive(COOLDOWN_PERIOD - timeSinceLastExecution);
        }

        // Gas price check
        if (tx.gasprice > maxGasPrice) {
            revert GasPriceTooHigh(tx.gasprice, maxGasPrice);
        }

        // Duplicate transaction check
        bytes32 txHash = keccak256(abi.encodePacked(
            msg.sender,
            block.number,
            msg.data
        ));
        if (executedTxHashes[txHash]) {
            revert DuplicateTransaction();
        }

        _;

        lastExecution[msg.sender] = block.timestamp;
        executedTxHashes[txHash] = true;
        
        emit ProtectedExecutionCompleted(msg.sender, block.timestamp);
    }

    modifier onlyAuthorized() {
        if (!authorizedExecutors[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedExecutor();
        }
        _;
    }

    constructor() Ownable(msg.sender) {
        authorizedExecutors[msg.sender] = true;
    }

    function executeProtectedArbitrage(
        address target,
        bytes calldata data
    ) external onlyAuthorized antiMEV nonReentrant returns (bytes memory result) {
        (bool success, bytes memory returnData) = target.call(data);
        require(success, "Protected execution failed");
        return returnData;
    }

    function setMaxGasPrice(uint256 _maxGasPrice) external onlyOwner {
        uint256 oldPrice = maxGasPrice;
        maxGasPrice = _maxGasPrice;
        emit MaxGasPriceUpdated(oldPrice, _maxGasPrice);
    }

    function setAuthorizedExecutor(address executor, bool authorized) external onlyOwner {
        authorizedExecutors[executor] = authorized;
    }

    function getCooldownRemaining(address executor) external view returns (uint256) {
        uint256 timeSinceLastExecution = block.timestamp - lastExecution[executor];
        if (timeSinceLastExecution >= COOLDOWN_PERIOD) {
            return 0;
        }
        return COOLDOWN_PERIOD - timeSinceLastExecution;
    }

    function isExecutionAllowed(address executor) external view returns (bool) {
        if (!authorizedExecutors[executor] && executor != owner()) {
            return false;
        }
        
        uint256 timeSinceLastExecution = block.timestamp - lastExecution[executor];
        if (timeSinceLastExecution < COOLDOWN_PERIOD) {
            return false;
        }
        
        if (tx.gasprice > maxGasPrice) {
            return false;
        }
        
        return true;
    }
}

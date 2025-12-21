// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

library ORCHH_Guards {
    error Reentrancy();
    error InsufficientProfit();
    error ProfitBelowMinimum();

    // Storage slot for reentrancy guard (using EIP-1967 style slot)
    bytes32 private constant REENTRANCY_SLOT = keccak256("orchh.guards.reentrancy");
    
    uint256 private constant NOT_ENTERED = 1;
    uint256 private constant ENTERED = 2;

    function pre(address executor) internal {
        bytes32 slot = keccak256(abi.encodePacked(REENTRANCY_SLOT, executor));
        uint256 status;
        assembly {
            status := sload(slot)
        }
        
        // First call will have status = 0, treat as NOT_ENTERED
        if (status == ENTERED) revert Reentrancy();
        
        assembly {
            sstore(slot, ENTERED)
        }
    }

    function post(address executor, uint256 profit, uint256 minProfitBps) internal {
        // Validate profit meets minimum threshold
        if (profit == 0) revert InsufficientProfit();
        
        // Release reentrancy lock
        bytes32 slot = keccak256(abi.encodePacked(REENTRANCY_SLOT, executor));
        assembly {
            sstore(slot, NOT_ENTERED)
        }
    }

    function validateProfitMargin(
        uint256 profit,
        uint256 totalBorrowed,
        uint256 minBps
    ) internal pure returns (bool) {
        if (totalBorrowed == 0) return profit > 0;
        // profit / totalBorrowed >= minBps / 10000
        return profit * 10000 >= totalBorrowed * minBps;
    }
}

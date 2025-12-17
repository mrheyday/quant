// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract ExecutionTrigger is Ownable {
    
    struct Trigger {
        string triggerType;
        uint256 activationThreshold;
        bytes executionPayload;
        bool autoExecute;
        uint256 cooldownPeriod;
        uint256 lastExecuted;
        bool active;
    }
    
    struct ProcessedIntel {
        bytes32 intelHash;
        uint256 confidenceScore;
        uint256 urgencyLevel;
        string opportunityType;
        uint256 estimatedProfit;
        uint256 riskAssessment;
        uint256 timestamp;
    }
    
    mapping(bytes32 => Trigger) public triggers;
    bytes32[] public activeTriggers;
    
    event TriggerSetup(bytes32 indexed triggerHash, string triggerType, uint256 threshold);
    event TriggerExecuted(bytes32 indexed triggerHash, bytes32 intelHash);
    event TriggerActivationFailed(bytes32 indexed triggerHash, string reason);

    constructor() Ownable(msg.sender) {}

    function setupExecutionTrigger(
        string memory conditionType,
        uint256 threshold,
        bytes memory payload
    ) external onlyOwner returns (bytes32 triggerHash) {
        
        triggerHash = keccak256(abi.encodePacked(conditionType, threshold, payload));
        
        triggers[triggerHash] = Trigger({
            triggerType: conditionType,
            activationThreshold: threshold,
            executionPayload: payload,
            autoExecute: true,
            cooldownPeriod: 60,  // 1 minute cooldown
            lastExecuted: 0,
            active: true
        });
        
        activeTriggers.push(triggerHash);
        
        emit TriggerSetup(triggerHash, conditionType, threshold);
        
        return triggerHash;
    }

    function shouldTriggerExecute(ProcessedIntel memory intel, Trigger memory trigger) 
        internal view returns (bool) {
        
        if (!trigger.active || !trigger.autoExecute) {
            return false;
        }
        
        // Check cooldown
        if (block.timestamp < trigger.lastExecuted + trigger.cooldownPeriod) {
            return false;
        }
        
        // Check threshold
        if (intel.estimatedProfit < trigger.activationThreshold) {
            return false;
        }
        
        return true;
    }

    function checkAndExecuteTriggers(ProcessedIntel memory intel) 
        external returns (uint256 executedCount) {
        
        executedCount = 0;
        
        for (uint256 i = 0; i < activeTriggers.length; i++) {
            bytes32 triggerHash = activeTriggers[i];
            Trigger storage trigger = triggers[triggerHash];
            
            if (shouldTriggerExecute(intel, trigger)) {
                // Update last executed time
                trigger.lastExecuted = block.timestamp;
                
                emit TriggerExecuted(triggerHash, intel.intelHash);
                executedCount++;
            }
        }
        
        return executedCount;
    }

    function getTrigger(bytes32 triggerHash) 
        external view returns (Trigger memory) {
        return triggers[triggerHash];
    }

    function getActiveTriggers() 
        external view returns (bytes32[] memory) {
        return activeTriggers;
    }

    function toggleTrigger(bytes32 triggerHash, bool active) 
        external onlyOwner {
        triggers[triggerHash].active = active;
    }

    function updateCooldown(bytes32 triggerHash, uint256 newCooldown) 
        external onlyOwner {
        triggers[triggerHash].cooldownPeriod = newCooldown;
    }

    function updateThreshold(bytes32 triggerHash, uint256 newThreshold) 
        external onlyOwner {
        triggers[triggerHash].activationThreshold = newThreshold;
    }
}

// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract IntelligenceProcessor is Ownable {
    
    struct ProcessedIntel {
        bytes32 intelHash;
        uint256 confidenceScore;
        uint256 urgencyLevel;
        string opportunityType;
        uint256 estimatedProfit;
        uint256 riskAssessment;
        uint256 timestamp;
    }
    
    struct OpportunityCondition {
        string conditionType;
        uint256 minimumThreshold;
        uint256 maximumThreshold;
        uint256 confidenceRequired;
        uint256 riskTolerance;
        bool active;
    }
    
    mapping(bytes32 => ProcessedIntel) public processedIntelligence;
    mapping(string => bytes32[]) public opportunitiesByType;
    mapping(string => OpportunityCondition) public conditions;
    
    event IntelProcessed(
        bytes32 indexed intelHash,
        string opportunityType,
        uint256 estimatedProfit,
        uint256 confidenceScore
    );
    
    event ConditionSet(string indexed conditionName, uint256 minThreshold, uint256 maxThreshold);
    event OpportunityFiltered(bytes32 indexed intelHash, string condition, bool passed);

    constructor() Ownable(msg.sender) {}

    function processRawIntel(
        bytes memory rawData,
        string memory opportunityType
    ) external returns (ProcessedIntel memory) {
        
        bytes32 intelHash = keccak256(rawData);
        
        // Multi-stage intelligence processing
        uint256 confidence = calculateConfidenceScore(rawData);
        uint256 urgency = assessUrgencyLevel(rawData);
        uint256 profit = estimateProfitPotential(rawData);
        uint256 risk = calculateRiskAssessment(rawData);
        
        ProcessedIntel memory processed = ProcessedIntel({
            intelHash: intelHash,
            confidenceScore: confidence,
            urgencyLevel: urgency,
            opportunityType: opportunityType,
            estimatedProfit: profit,
            riskAssessment: risk,
            timestamp: block.timestamp
        });
        
        processedIntelligence[intelHash] = processed;
        opportunitiesByType[opportunityType].push(intelHash);
        
        emit IntelProcessed(intelHash, opportunityType, profit, confidence);
        
        return processed;
    }

    function calculateConfidenceScore(bytes memory data) 
        public pure returns (uint256 score) {
        
        // Score based on data quality and completeness
        uint256 dataLength = data.length;
        
        if (dataLength < 100) {
            score = 40;
        } else if (dataLength < 500) {
            score = 60;
        } else if (dataLength < 1000) {
            score = 80;
        } else {
            score = 90;
        }
        
        return score;
    }

    function assessUrgencyLevel(bytes memory data) 
        public view returns (uint256 urgency) {
        
        // Urgency based on data characteristics and time
        urgency = 50 + ((block.timestamp % 50));
        return urgency;
    }

    function estimateProfitPotential(bytes memory data) 
        public pure returns (uint256 profit) {
        
        // Estimate profit based on data patterns
        bytes32 hash = keccak256(data);
        uint256 seed = uint256(hash) % 100;
        profit = 1000 + (seed * 100);
        return profit;
    }

    function calculateRiskAssessment(bytes memory data) 
        public pure returns (uint256 risk) {
        
        // Calculate risk based on data characteristics
        uint256 dataLength = data.length;
        
        if (dataLength < 100) {
            risk = 80;  // High risk for minimal data
        } else if (dataLength < 500) {
            risk = 60;
        } else if (dataLength < 1000) {
            risk = 40;
        } else {
            risk = 20;  // Lower risk for comprehensive data
        }
        
        return risk;
    }

    function setOpportunityCondition(
        string memory conditionName,
        uint256 minThreshold,
        uint256 maxThreshold,
        uint256 confidence,
        uint256 riskTol
    ) external onlyOwner {
        
        conditions[conditionName] = OpportunityCondition({
            conditionType: conditionName,
            minimumThreshold: minThreshold,
            maximumThreshold: maxThreshold,
            confidenceRequired: confidence,
            riskTolerance: riskTol,
            active: true
        });
        
        emit ConditionSet(conditionName, minThreshold, maxThreshold);
    }

    function evaluateOpportunity(
        bytes32 intelHash,
        string memory conditionName
    ) public view returns (bool meetsConditions) {
        
        ProcessedIntel memory intel = processedIntelligence[intelHash];
        OpportunityCondition memory condition = conditions[conditionName];
        
        if (!condition.active) {
            return false;
        }
        
        // Multi-factor condition evaluation
        meetsConditions = (
            intel.estimatedProfit >= condition.minimumThreshold &&
            intel.estimatedProfit <= condition.maximumThreshold &&
            intel.confidenceScore >= condition.confidenceRequired &&
            intel.riskAssessment <= condition.riskTolerance
        );
        
        return meetsConditions;
    }

    function filterOpportunitiesByCondition(
        bytes32[] memory intelHashes,
        string memory conditionName
    ) external returns (bytes32[] memory filtered) {
        
        uint256 matchCount = 0;
        bytes32[] memory tempFiltered = new bytes32[](intelHashes.length);
        
        for (uint256 i = 0; i < intelHashes.length; i++) {
            if (evaluateOpportunity(intelHashes[i], conditionName)) {
                tempFiltered[matchCount] = intelHashes[i];
                matchCount++;
                emit OpportunityFiltered(intelHashes[i], conditionName, true);
            } else {
                emit OpportunityFiltered(intelHashes[i], conditionName, false);
            }
        }
        
        // Create result array of correct size
        filtered = new bytes32[](matchCount);
        for (uint256 i = 0; i < matchCount; i++) {
            filtered[i] = tempFiltered[i];
        }
        
        return filtered;
    }

    function getIntelligence(bytes32 intelHash) 
        external view returns (ProcessedIntel memory) {
        return processedIntelligence[intelHash];
    }

    function getOpportunitiesByType(string memory oppType) 
        external view returns (bytes32[] memory) {
        return opportunitiesByType[oppType];
    }

    function getCondition(string memory conditionName) 
        external view returns (OpportunityCondition memory) {
        return conditions[conditionName];
    }

    function toggleCondition(string memory conditionName, bool active) 
        external onlyOwner {
        conditions[conditionName].active = active;
    }
}

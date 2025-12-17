// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract QuantumAssessmentEngine is Ownable {
    
    struct TradeAssessment {
        uint256 profitScore;
        uint256 riskScore;
        uint256 securityScore;
        uint256 anonymityScore;
        uint256 compositeScore;
        bool approved;
        string rejectionReason;
        uint256 timestamp;
    }
    
    struct AssessmentWeights {
        uint256 profitWeight;      // 0-100%
        uint256 riskWeight;        // 0-100%
        uint256 securityWeight;    // 0-100%
        uint256 anonymityWeight;   // 0-100%
    }
    
    struct RiskFactors {
        uint256 marketRisk;
        uint256 liquidityRisk;
        uint256 smartContractRisk;
        uint256 regulatoryRisk;
        uint256 counterpartyRisk;
        uint256 executionRisk;
        uint256 blackSwanRisk;
    }
    
    AssessmentWeights public currentWeights = AssessmentWeights({
        profitWeight: 30,
        riskWeight: 25,
        securityWeight: 30,
        anonymityWeight: 15
    });
    
    mapping(bytes32 => TradeAssessment) public assessments;
    mapping(address => TradeAssessment[]) public addressAssessments;
    
    uint256 public minProfitScore = 50;
    uint256 public minRiskScore = 50;
    uint256 public minSecurityScore = 70;
    uint256 public minAnonymityScore = 50;
    uint256 public minCompositeScore = 60;
    
    event AssessmentCompleted(
        bytes32 indexed assessmentHash,
        uint256 compositeScore,
        bool approved
    );
    
    event WeightsUpdated(
        uint256 profitWeight,
        uint256 riskWeight,
        uint256 securityWeight,
        uint256 anonymityWeight
    );

    error InvalidWeights();
    error AssessmentFailed(string reason);

    constructor() Ownable(msg.sender) {}

    function assessTradeOpportunity(
        address token,
        uint256 amount,
        bytes memory tradeData
    ) external returns (TradeAssessment memory assessment) {
        // Multi-dimensional assessment
        uint256 profitScore = calculateProfitScore(token, amount, tradeData);
        uint256 riskScore = calculateRiskScore(token, amount, tradeData);
        uint256 securityScore = calculateSecurityScore(tradeData);
        uint256 anonymityScore = calculateAnonymityScore(tradeData);
        
        // Weighted composite scoring
        assessment.compositeScore = (
            profitScore * currentWeights.profitWeight +
            riskScore * currentWeights.riskWeight +
            securityScore * currentWeights.securityWeight +
            anonymityScore * currentWeights.anonymityWeight
        ) / 100;
        
        // Approval logic with multi-factor thresholds
        assessment.approved = (
            profitScore >= minProfitScore &&
            riskScore >= minRiskScore &&
            securityScore >= minSecurityScore &&
            anonymityScore >= minAnonymityScore &&
            assessment.compositeScore >= minCompositeScore
        );
        
        if (!assessment.approved) {
            if (profitScore < minProfitScore) {
                assessment.rejectionReason = "Insufficient profit potential";
            } else if (riskScore < minRiskScore) {
                assessment.rejectionReason = "Risk too high";
            } else if (securityScore < minSecurityScore) {
                assessment.rejectionReason = "Security concerns";
            } else if (anonymityScore < minAnonymityScore) {
                assessment.rejectionReason = "Insufficient anonymity";
            } else {
                assessment.rejectionReason = "Composite score below threshold";
            }
        }
        
        assessment.profitScore = profitScore;
        assessment.riskScore = riskScore;
        assessment.securityScore = securityScore;
        assessment.anonymityScore = anonymityScore;
        assessment.timestamp = block.timestamp;
        
        // Store assessment
        bytes32 assessmentHash = keccak256(abi.encodePacked(token, amount, tradeData));
        assessments[assessmentHash] = assessment;
        addressAssessments[msg.sender].push(assessment);
        
        emit AssessmentCompleted(assessmentHash, assessment.compositeScore, assessment.approved);
        
        return assessment;
    }

    function calculateProfitScore(
        address token,
        uint256 amount,
        bytes memory tradeData
    ) public view returns (uint256 score) {
        score = 70;
        
        // Adjust based on trade size
        if (amount < 1 ether) {
            score += 10;
        } else if (amount > 100 ether) {
            score = score > 15 ? score - 15 : 0;
        }
        
        // Adjust based on trade data characteristics
        if (tradeData.length > 0) {
            score = (score * 110) / 100; // Slight boost for complex trades
        }
        
        return score > 100 ? 100 : score;
    }

    function calculateRiskScore(
        address token,
        uint256 amount,
        bytes memory tradeData
    ) public view returns (uint256 score) {
        RiskFactors memory factors = assessAllRiskFactors(token, amount, tradeData);
        
        // Multi-factor risk aggregation
        uint256 compositeRisk = (
            factors.marketRisk * 20 +
            factors.liquidityRisk * 15 +
            factors.smartContractRisk * 25 +
            factors.regulatoryRisk * 10 +
            factors.counterpartyRisk * 15 +
            factors.executionRisk * 10 +
            factors.blackSwanRisk * 5
        ) / 100;
        
        // Convert to score (higher = better)
        score = compositeRisk > 100 ? 0 : 100 - compositeRisk;
    }

    function assessAllRiskFactors(
        address token,
        uint256 amount,
        bytes memory tradeData
    ) internal view returns (RiskFactors memory factors) {
        factors.marketRisk = 40;
        factors.liquidityRisk = amount > 100 ether ? 50 : 30;
        factors.smartContractRisk = tradeData.length > 1000 ? 50 : 30;
        factors.regulatoryRisk = 20;
        factors.counterpartyRisk = 25;
        factors.executionRisk = 30;
        factors.blackSwanRisk = 10;
    }

    function calculateSecurityScore(bytes memory tradeData) 
        public view returns (uint256 score) {
        
        score = 85;
        
        // Penalize large payloads
        if (tradeData.length > 10000) {
            score = score > 15 ? score - 15 : 0;
        }
        
        // Bonus for specific security markers
        // (In production, would check actual security features)
        if (tradeData.length > 100) {
            score += 5;
        }
        
        return score > 100 ? 100 : score;
    }

    function calculateAnonymityScore(bytes memory tradeData) 
        public view returns (uint256 score) {
        
        score = 65;
        
        // Check for privacy-enhancing characteristics
        if (tradeData.length > 500) {
            score += 10;
        }
        
        if (tradeData.length > 1000) {
            score += 10;
        }
        
        return score > 100 ? 100 : score;
    }

    function updateWeights(
        uint256 profitWeight,
        uint256 riskWeight,
        uint256 securityWeight,
        uint256 anonymityWeight
    ) external onlyOwner {
        uint256 total = profitWeight + riskWeight + securityWeight + anonymityWeight;
        if (total == 0) revert InvalidWeights();
        
        // Normalize to sum to 100
        currentWeights.profitWeight = (profitWeight * 100) / total;
        currentWeights.riskWeight = (riskWeight * 100) / total;
        currentWeights.securityWeight = (securityWeight * 100) / total;
        currentWeights.anonymityWeight = (anonymityWeight * 100) / total;
        
        emit WeightsUpdated(
            currentWeights.profitWeight,
            currentWeights.riskWeight,
            currentWeights.securityWeight,
            currentWeights.anonymityWeight
        );
    }

    function updateThresholds(
        uint256 _minProfit,
        uint256 _minRisk,
        uint256 _minSecurity,
        uint256 _minAnonymity,
        uint256 _minComposite
    ) external onlyOwner {
        minProfitScore = _minProfit;
        minRiskScore = _minRisk;
        minSecurityScore = _minSecurity;
        minAnonymityScore = _minAnonymity;
        minCompositeScore = _minComposite;
    }

    function getAssessment(bytes32 assessmentHash) 
        external view returns (TradeAssessment memory) {
        return assessments[assessmentHash];
    }

    function getUserAssessments(address user) 
        external view returns (TradeAssessment[] memory) {
        return addressAssessments[user];
    }
}

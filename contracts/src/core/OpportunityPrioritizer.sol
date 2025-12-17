// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract OpportunityPrioritizer {
    
    struct ProcessedIntel {
        bytes32 intelHash;
        uint256 confidenceScore;
        uint256 urgencyLevel;
        string opportunityType;
        uint256 estimatedProfit;
        uint256 riskAssessment;
        uint256 timestamp;
    }
    
    function calculateOpportunityScore(ProcessedIntel memory intel) 
        public pure returns (uint256 score) {
        
        // Multi-factor scoring algorithm
        uint256 profitScore = intel.estimatedProfit * 40 / 100;       // 40% weight
        uint256 confidenceScore = intel.confidenceScore * 30 / 100;   // 30% weight
        uint256 riskScore = (100 > intel.riskAssessment ? 100 - intel.riskAssessment : 0) * 20 / 100; // 20% weight
        uint256 urgencyScore = intel.urgencyLevel * 10 / 100;         // 10% weight
        
        score = profitScore + confidenceScore + riskScore + urgencyScore;
        
        // Apply bonus for high-confidence opportunities
        if (intel.confidenceScore > 90) {
            score = score * 110 / 100;
        }
        
        return score;
    }
    
    function prioritizeOpportunities(ProcessedIntel[] memory opportunities) 
        external pure returns (ProcessedIntel[] memory prioritized) {
        
        // Bubble sort by opportunity score (descending)
        for (uint256 i = 0; i < opportunities.length; i++) {
            for (uint256 j = i + 1; j < opportunities.length; j++) {
                uint256 scoreI = calculateOpportunityScore(opportunities[i]);
                uint256 scoreJ = calculateOpportunityScore(opportunities[j]);
                
                if (scoreJ > scoreI) {
                    // Swap positions
                    ProcessedIntel memory temp = opportunities[i];
                    opportunities[i] = opportunities[j];
                    opportunities[j] = temp;
                }
            }
        }
        
        return opportunities;
    }
    
    function getTopOpportunities(ProcessedIntel[] memory opportunities, uint256 topCount)
        external pure returns (ProcessedIntel[] memory top) {
        
        // Sort opportunities by score (descending)
        for (uint256 i = 0; i < opportunities.length; i++) {
            for (uint256 j = i + 1; j < opportunities.length; j++) {
                uint256 scoreI = calculateOpportunityScore(opportunities[i]);
                uint256 scoreJ = calculateOpportunityScore(opportunities[j]);
                
                if (scoreJ > scoreI) {
                    // Swap positions
                    ProcessedIntel memory temp = opportunities[i];
                    opportunities[i] = opportunities[j];
                    opportunities[j] = temp;
                }
            }
        }
        
        // Return top N
        uint256 count = topCount > opportunities.length ? opportunities.length : topCount;
        top = new ProcessedIntel[](count);
        
        for (uint256 i = 0; i < count; i++) {
            top[i] = opportunities[i];
        }
        
        return top;
    }
}

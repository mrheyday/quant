// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/core/QuantumAssessmentEngine.sol";

contract AssessmentEngineFuzzTest is Test {
    QuantumAssessmentEngine assessmentEngine;

    function setUp() public {
        assessmentEngine = new QuantumAssessmentEngine();
    }

    // FUZZ TEST: Profit score calculation bounds
    function fuzz_ProfitScoreBounds(
        address token,
        uint256 amount,
        bytes memory data
    ) public {
        uint256 score = assessmentEngine.calculateProfitScore(token, amount, data);
        
        // Score should be between 0 and 100
        assertTrue(score <= 100);
        assertTrue(score >= 0);
    }

    // FUZZ TEST: Score calculation determinism
    function fuzz_ScoreCalculationDeterminism(
        address token,
        uint256 amount,
        bytes memory data
    ) public {
        uint256 score1 = assessmentEngine.calculateProfitScore(token, amount, data);
        uint256 score2 = assessmentEngine.calculateProfitScore(token, amount, data);
        
        // Same inputs must produce same outputs
        assertEq(score1, score2);
    }

    // FUZZ TEST: Assessment with zero amount
    function fuzz_AssessmentZeroAmount(
        address token,
        bytes memory data
    ) public {
        uint256 profitScore = assessmentEngine.calculateProfitScore(token, 0, data);
        
        // Score should be valid even with zero amount
        assertTrue(profitScore <= 100);
        assertTrue(profitScore >= 0);
    }

    // FUZZ TEST: Assessment with maximum amount
    function fuzz_AssessmentMaxAmount(
        address token,
        bytes memory data
    ) public {
        uint256 profitScore = assessmentEngine.calculateProfitScore(token, type(uint256).max, data);
        
        // Score should be valid even with maximum amount
        assertTrue(profitScore <= 100);
        assertTrue(profitScore >= 0);
    }

    // FUZZ TEST: Different tokens produce valid scores
    function fuzz_DifferentTokensValidScores(
        address[] calldata tokens,
        uint256 amount,
        bytes memory data
    ) public {
        vm.assume(tokens.length <= 50);

        for (uint256 i = 0; i < tokens.length; i++) {
            uint256 score = assessmentEngine.calculateProfitScore(tokens[i], amount, data);
            assertTrue(score <= 100);
            assertTrue(score >= 0);
        }
    }

    // FUZZ TEST: Assessment score consistency across calls
    function fuzz_AssessmentConsistencyMultipleCalls(
        address token,
        uint256 amount,
        bytes memory data,
        uint256 numCalls
    ) public {
        vm.assume(numCalls > 0 && numCalls <= 10);

        uint256 firstScore = assessmentEngine.calculateProfitScore(token, amount, data);
        
        for (uint256 i = 1; i < numCalls; i++) {
            uint256 currentScore = assessmentEngine.calculateProfitScore(token, amount, data);
            assertEq(currentScore, firstScore);
        }
    }

    // FUZZ TEST: Data parameter doesn't cause overflow
    function fuzz_LargeDataNoOverflow(
        address token,
        uint256 amount
    ) public {
        bytes memory largeData = new bytes(10000);
        
        // Should not revert or overflow
        uint256 score = assessmentEngine.calculateProfitScore(token, amount, largeData);
        assertTrue(score <= 100);
    }

    // FUZZ TEST: Score scaling with amount
    function fuzz_ScoreScalingConsistency(
        address token,
        uint256 amount1,
        uint256 amount2,
        bytes memory data
    ) public {
        vm.assume(amount1 > 0 && amount2 > 0);

        uint256 score1 = assessmentEngine.calculateProfitScore(token, amount1, data);
        uint256 score2 = assessmentEngine.calculateProfitScore(token, amount2, data);
        
        // Both scores should be valid
        assertTrue(score1 <= 100 && score1 >= 0);
        assertTrue(score2 <= 100 && score2 >= 0);
    }
}

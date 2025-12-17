// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract RiskEngine is Ownable {
    struct RiskParameters {
        uint256 maxTradeSize;
        uint256 minLiquidity;
        uint256 maxSlippage; // In basis points
        uint256 maxGasPrice;
    }

    RiskParameters public defaultParams;
    
    mapping(address => uint256) public tokenRiskScores;
    mapping(address => bool) public blacklistedTokens;
    mapping(address => bool) public whitelistedDexes;

    event RiskAssessed(address[] path, uint256 amount, uint256 score);
    event TokenRiskScoreUpdated(address indexed token, uint256 score);
    event TokenBlacklisted(address indexed token, bool blacklisted);
    event DexWhitelisted(address indexed dex, bool whitelisted);

    constructor() Ownable(msg.sender) {
        defaultParams = RiskParameters({
            maxTradeSize: 1000 ether,
            minLiquidity: 100 ether,
            maxSlippage: 100, // 1%
            maxGasPrice: 500 gwei
        });
    }

    function assessTrade(
        address[] memory path,
        uint256 amount
    ) external view returns (uint256 score) {
        // Start with base score of 100
        score = 100;

        // Check trade size
        if (amount > defaultParams.maxTradeSize) {
            score -= 30;
        }

        // Check path tokens for blacklist and risk scores
        for (uint256 i = 0; i < path.length; i++) {
            if (blacklistedTokens[path[i]]) {
                return 0; // Immediate rejection
            }
            
            uint256 tokenScore = tokenRiskScores[path[i]];
            if (tokenScore > 0) {
                score = score > tokenScore ? score - tokenScore : 0;
            }
        }

        // Check gas price
        if (tx.gasprice > defaultParams.maxGasPrice) {
            score -= 20;
        }

        // Path length penalty (longer paths = more risk)
        if (path.length > 3) {
            score -= (path.length - 3) * 5;
        }

        // Ensure score doesn't go negative
        if (score > 100) score = 100;

        return score;
    }

    function setDefaultParams(RiskParameters memory params) external onlyOwner {
        defaultParams = params;
    }

    function setTokenRiskScore(address token, uint256 score) external onlyOwner {
        tokenRiskScores[token] = score;
        emit TokenRiskScoreUpdated(token, score);
    }

    function setTokenBlacklist(address token, bool blacklisted) external onlyOwner {
        blacklistedTokens[token] = blacklisted;
        emit TokenBlacklisted(token, blacklisted);
    }

    function setDexWhitelist(address dex, bool whitelisted) external onlyOwner {
        whitelistedDexes[dex] = whitelisted;
        emit DexWhitelisted(dex, whitelisted);
    }

    function getDefaultParams() external view returns (RiskParameters memory) {
        return defaultParams;
    }
}

// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

interface IBridge {
    function executeCrossChainTrade(
        uint256 toChain,
        address token,
        uint256 amount,
        uint256 minProfit
    ) external payable returns (uint256 profit);
}

contract CrossChainRouter is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    struct ChainConfig {
        address bridge;
        uint256 minAmount;
        uint256 maxAmount;
        bool active;
    }

    mapping(uint256 => ChainConfig) public chainConfigs;
    mapping(uint256 => bool) public supportedChains;
    mapping(address => bool) public authorizedExecutors;

    uint256 public totalCrossChainTrades;
    uint256 public totalCrossChainProfit;

    event CrossChainArbitrageExecuted(
        uint256 indexed fromChain,
        uint256 indexed toChain,
        address indexed token,
        uint256 amount,
        uint256 profit,
        uint256 timestamp
    );
    event ChainConfigured(uint256 indexed chainId, address bridge, bool active);
    event ExecutorAuthorized(address indexed executor, bool authorized);

    error UnsupportedChain(uint256 chainId);
    error UnauthorizedExecutor();
    error AmountOutOfRange(uint256 amount, uint256 min, uint256 max);
    error CrossChainFailed();

    modifier onlyAuthorized() {
        if (!authorizedExecutors[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedExecutor();
        }
        _;
    }

    constructor() Ownable(msg.sender) {
        authorizedExecutors[msg.sender] = true;
    }

    function executeCrossChainArbitrage(
        uint256 fromChain,
        uint256 toChain,
        address token,
        uint256 amount,
        uint256 minProfit
    ) external payable onlyAuthorized nonReentrant returns (uint256 profit) {
        if (!supportedChains[fromChain]) revert UnsupportedChain(fromChain);
        if (!supportedChains[toChain]) revert UnsupportedChain(toChain);

        ChainConfig memory config = chainConfigs[fromChain];
        if (!config.active) revert UnsupportedChain(fromChain);

        if (amount < config.minAmount || amount > config.maxAmount) {
            revert AmountOutOfRange(amount, config.minAmount, config.maxAmount);
        }

        IBridge bridge = IBridge(config.bridge);

        // Execute cross-chain arbitrage
        profit = bridge.executeCrossChainTrade{value: msg.value}(
            toChain,
            token,
            amount,
            minProfit
        );

        if (profit < minProfit) revert CrossChainFailed();

        totalCrossChainTrades++;
        totalCrossChainProfit += profit;

        emit CrossChainArbitrageExecuted(
            fromChain,
            toChain,
            token,
            amount,
            profit,
            block.timestamp
        );
    }

    function configureChain(
        uint256 chainId,
        address bridge,
        uint256 minAmount,
        uint256 maxAmount,
        bool active
    ) external onlyOwner {
        chainConfigs[chainId] = ChainConfig({
            bridge: bridge,
            minAmount: minAmount,
            maxAmount: maxAmount,
            active: active
        });
        supportedChains[chainId] = active;
        emit ChainConfigured(chainId, bridge, active);
    }

    function setAuthorizedExecutor(address executor, bool authorized) external onlyOwner {
        authorizedExecutors[executor] = authorized;
        emit ExecutorAuthorized(executor, authorized);
    }

    function getSupportedChains() external view returns (uint256[] memory) {
        // Return common chain IDs that are supported
        uint256[] memory chains = new uint256[](11);
        uint256 count = 0;
        
        uint256[11] memory commonChains = [
            uint256(1),      // Ethereum
            uint256(42161),  // Arbitrum
            uint256(10),     // Optimism
            uint256(8453),   // Base
            uint256(324),    // zkSync
            uint256(1101),   // Polygon zkEVM
            uint256(59144),  // Linea
            uint256(534352), // Scroll
            uint256(137),    // Polygon
            uint256(56),     // BSC
            uint256(43114)   // Avalanche
        ];
        
        for (uint256 i = 0; i < commonChains.length; i++) {
            if (supportedChains[commonChains[i]]) {
                chains[count] = commonChains[i];
                count++;
            }
        }
        
        return chains;
    }

    function getStats() external view returns (
        uint256 _totalTrades,
        uint256 _totalProfit
    ) {
        return (totalCrossChainTrades, totalCrossChainProfit);
    }

    receive() external payable {}
}

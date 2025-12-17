// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Script, console} from "forge-std/Script.sol";
import {FeeVault} from "../src/FeeVault.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract DeployScript is Script {
    struct DeploymentConfig {
        address asset;
        string name;
        string symbol;
        address admin;
        address feeRecipient;
        uint256 depositFee;
        uint256 withdrawFee;
        uint256 performanceFee;
    }

    function getConfig() internal view returns (DeploymentConfig memory) {
        if (block.chainid == 1) {
            return DeploymentConfig({
                asset: 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48,
                name: "USDC Fee Vault",
                symbol: "fvUSDC",
                admin: msg.sender,
                feeRecipient: msg.sender,
                depositFee: 50,
                withdrawFee: 50,
                performanceFee: 1000
            });
        } else if (block.chainid == 42161) {
            return DeploymentConfig({
                asset: 0xaf88d065e77c8cC2239327C5EDb3A432268e5831,
                name: "USDC Fee Vault",
                symbol: "fvUSDC",
                admin: msg.sender,
                feeRecipient: msg.sender,
                depositFee: 50,
                withdrawFee: 50,
                performanceFee: 1000
            });
        } else if (block.chainid == 10) {
            return DeploymentConfig({
                asset: 0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85,
                name: "USDC Fee Vault",
                symbol: "fvUSDC",
                admin: msg.sender,
                feeRecipient: msg.sender,
                depositFee: 50,
                withdrawFee: 50,
                performanceFee: 1000
            });
        } else if (block.chainid == 8453) {
            return DeploymentConfig({
                asset: 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913,
                name: "USDC Fee Vault",
                symbol: "fvUSDC",
                admin: msg.sender,
                feeRecipient: msg.sender,
                depositFee: 50,
                withdrawFee: 50,
                performanceFee: 1000
            });
        } else {
            revert("Unsupported chain");
        }
    }

    function run() external {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");
        
        DeploymentConfig memory config = getConfig();

        console.log("Deploying FeeVault on chain:", block.chainid);
        console.log("Asset:", config.asset);
        console.log("Admin:", config.admin);
        console.log("Fee Recipient:", config.feeRecipient);

        vm.startBroadcast(deployerPrivateKey);

        FeeVault vault = new FeeVault(
            IERC20(config.asset),
            config.name,
            config.symbol,
            config.admin,
            config.feeRecipient
        );

        console.log("FeeVault deployed at:", address(vault));

        if (config.depositFee > 0) {
            vault.setDepositFee(config.depositFee);
            console.log("Deposit fee set to:", config.depositFee);
        }

        if (config.withdrawFee > 0) {
            vault.setWithdrawFee(config.withdrawFee);
            console.log("Withdraw fee set to:", config.withdrawFee);
        }

        if (config.performanceFee > 0) {
            vault.setPerformanceFee(config.performanceFee);
            console.log("Performance fee set to:", config.performanceFee);
        }

        vm.stopBroadcast();

        console.log("");
        console.log("=== Deployment Complete ===");
        console.log("Chain ID:", block.chainid);
        console.log("Vault Address:", address(vault));
        console.log("Asset:", config.asset);
        console.log("Admin:", config.admin);
    }
}

contract DeployTestnet is Script {
    function run() external {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");
        address deployer = vm.addr(deployerPrivateKey);

        console.log("Deploying to testnet with deployer:", deployer);

        vm.startBroadcast(deployerPrivateKey);

        MockERC20 token = new MockERC20("Test USDC", "tUSDC", 6);
        console.log("Mock token deployed at:", address(token));

        FeeVault vault = new FeeVault(
            IERC20(address(token)),
            "Test Fee Vault",
            "tfVAULT",
            deployer,
            deployer
        );
        console.log("FeeVault deployed at:", address(vault));

        vault.setDepositFee(100);
        vault.setWithdrawFee(50);

        token.mint(deployer, 1_000_000 * 10**6);
        console.log("Minted 1M tokens to deployer");

        vm.stopBroadcast();
    }
}

contract MockERC20 {
    string public name;
    string public symbol;
    uint8 public decimals;
    uint256 public totalSupply;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    constructor(string memory _name, string memory _symbol, uint8 _decimals) {
        name = _name;
        symbol = _symbol;
        decimals = _decimals;
    }

    function mint(address to, uint256 amount) external {
        balanceOf[to] += amount;
        totalSupply += amount;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        allowance[from][msg.sender] -= amount;
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        return true;
    }
}

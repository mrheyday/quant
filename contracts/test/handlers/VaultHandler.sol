// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {FeeVault} from "../../src/FeeVault.sol";
import {MockERC20} from "../../src/mocks/MockERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract VaultHandler is Test {
    FeeVault public vault;
    MockERC20 public token;

    uint256 public ghost_depositSum;
    uint256 public ghost_withdrawSum;
    uint256 public ghost_feesCollected;
    
    mapping(address => uint256) public ghost_userDeposits;
    mapping(address => uint256) public ghost_userWithdrawals;
    mapping(address => uint256) public ghost_userShares;

    address[] public actors;
    address internal currentActor;

    uint256 public callCount_deposit;
    uint256 public callCount_withdraw;
    uint256 public callCount_redeem;
    uint256 public callCount_claimRewards;

    modifier useActor(uint256 actorSeed) {
        currentActor = actors[bound(actorSeed, 0, actors.length - 1)];
        vm.startPrank(currentActor);
        _;
        vm.stopPrank();
    }

    modifier countCall(string memory name) {
        if (keccak256(bytes(name)) == keccak256("deposit")) callCount_deposit++;
        else if (keccak256(bytes(name)) == keccak256("withdraw")) callCount_withdraw++;
        else if (keccak256(bytes(name)) == keccak256("redeem")) callCount_redeem++;
        else if (keccak256(bytes(name)) == keccak256("claimRewards")) callCount_claimRewards++;
        _;
    }

    constructor(FeeVault _vault, MockERC20 _token) {
        vault = _vault;
        token = _token;

        for (uint256 i = 0; i < 5; i++) {
            address actor = makeAddr(string(abi.encodePacked("handler_actor", i)));
            actors.push(actor);
            token.mint(actor, 1e30);
            vm.prank(actor);
            token.approve(address(vault), type(uint256).max);
        }
    }

    function deposit(uint256 assets, uint256 actorSeed) 
        external 
        useActor(actorSeed) 
        countCall("deposit") 
    {
        assets = bound(assets, 1, 1e27);

        uint256 depositFee = vault.depositFee();
        uint256 fee = (assets * depositFee) / 10000;
        uint256 assetsAfterFee = assets - fee;

        uint256 sharesBefore = vault.balanceOf(currentActor);
        
        vault.deposit(assets, currentActor);

        uint256 sharesAfter = vault.balanceOf(currentActor);
        uint256 sharesMinted = sharesAfter - sharesBefore;

        ghost_depositSum += assetsAfterFee;
        ghost_feesCollected += fee;
        ghost_userDeposits[currentActor] += assetsAfterFee;
        ghost_userShares[currentActor] = sharesAfter;
    }

    function redeem(uint256 shares, uint256 actorSeed) 
        external 
        useActor(actorSeed) 
        countCall("redeem") 
    {
        uint256 userShares = vault.balanceOf(currentActor);
        if (userShares == 0) return;

        shares = bound(shares, 1, userShares);

        uint256 assets = vault.previewRedeem(shares);
        uint256 withdrawFee = vault.withdrawFee();
        uint256 fee = (assets * withdrawFee) / 10000;

        vault.redeem(shares, currentActor, currentActor);

        ghost_withdrawSum += assets;
        ghost_feesCollected += fee;
        ghost_userWithdrawals[currentActor] += assets;
        ghost_userShares[currentActor] = vault.balanceOf(currentActor);
    }

    function claimRewards(uint256 actorSeed) 
        external 
        useActor(actorSeed) 
        countCall("claimRewards") 
    {
        uint256 earned = vault.earned(currentActor);
        if (earned == 0) return;

        vault.claimRewards();
    }

    function warpTime(uint256 time) external {
        time = bound(time, 1, 7 days);
        vm.warp(block.timestamp + time);
    }

    function forEachActor(function(address) external func) external {
        for (uint256 i = 0; i < actors.length; i++) {
            func(actors[i]);
        }
    }

    function reduceActors(
        uint256 acc,
        function(uint256, address) external view returns (uint256) func
    ) external view returns (uint256) {
        for (uint256 i = 0; i < actors.length; i++) {
            acc = func(acc, actors[i]);
        }
        return acc;
    }

    function getActorCount() external view returns (uint256) {
        return actors.length;
    }

    function getActor(uint256 index) external view returns (address) {
        return actors[index];
    }

    function getCallCounts() external view returns (
        uint256 deposits,
        uint256 withdraws,
        uint256 redeems,
        uint256 claims
    ) {
        return (callCount_deposit, callCount_withdraw, callCount_redeem, callCount_claimRewards);
    }
}

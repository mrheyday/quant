// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test, console} from "forge-std/Test.sol";
import {FeeVault} from "../src/FeeVault.sol";
import {MockERC20} from "../src/mocks/MockERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract FeeVaultFuzzTest is Test {
    FeeVault public vault;
    MockERC20 public token;

    address public admin = makeAddr("admin");
    address public feeRecipient = makeAddr("feeRecipient");

    address[] public actors;

    function setUp() public {
        token = new MockERC20("Test Token", "TEST", 18);
        vault = new FeeVault(
            IERC20(address(token)),
            "Fee Vault",
            "fVAULT",
            admin,
            feeRecipient
        );

        for (uint256 i = 0; i < 5; i++) {
            address actor = makeAddr(string(abi.encodePacked("actor", i)));
            actors.push(actor);
            token.mint(actor, 1e30);
            vm.prank(actor);
            token.approve(address(vault), type(uint256).max);
        }

        token.mint(admin, 1e30);
        vm.prank(admin);
        token.approve(address(vault), type(uint256).max);
    }

    function testFuzz_Deposit(uint96 amount, uint256 actorSeed) public {
        amount = uint96(bound(amount, 1, 1e27));
        address actor = actors[bound(actorSeed, 0, actors.length - 1)];

        uint256 sharesBefore = vault.balanceOf(actor);
        uint256 totalAssetsBefore = vault.totalAssets();

        vm.prank(actor);
        uint256 shares = vault.deposit(amount, actor);

        assertGt(shares, 0, "Shares should be greater than zero");
        assertEq(vault.balanceOf(actor), sharesBefore + shares, "Shares balance mismatch");
        assertEq(vault.totalAssets(), totalAssetsBefore + amount, "Total assets mismatch");
    }

    function testFuzz_DepositWithFee(uint96 amount, uint256 fee, uint256 actorSeed) public {
        amount = uint96(bound(amount, 1e6, 1e27));
        fee = bound(fee, 0, 1000);
        address actor = actors[bound(actorSeed, 0, actors.length - 1)];

        vm.prank(admin);
        vault.setDepositFee(fee);

        uint256 expectedFee = (uint256(amount) * fee) / 10000;
        uint256 expectedDeposit = uint256(amount) - expectedFee;
        uint256 feeRecipientBefore = token.balanceOf(feeRecipient);

        vm.prank(actor);
        vault.deposit(amount, actor);

        if (fee > 0) {
            assertEq(
                token.balanceOf(feeRecipient), 
                feeRecipientBefore + expectedFee, 
                "Fee not collected correctly"
            );
        }
        assertEq(vault.totalAssets(), expectedDeposit, "Deposit after fee mismatch");
    }

    function testFuzz_WithdrawWithFee(uint96 depositAmount, uint256 withdrawFee, uint256 actorSeed) public {
        depositAmount = uint96(bound(depositAmount, 1e6, 1e27));
        withdrawFee = bound(withdrawFee, 0, 1000);
        address actor = actors[bound(actorSeed, 0, actors.length - 1)];

        vm.prank(admin);
        vault.setWithdrawFee(withdrawFee);

        vm.prank(actor);
        vault.deposit(depositAmount, actor);

        uint256 shares = vault.balanceOf(actor);
        uint256 expectedAssets = vault.previewRedeem(shares);
        uint256 expectedFee = (expectedAssets * withdrawFee) / 10000;
        uint256 feeRecipientBefore = token.balanceOf(feeRecipient);
        uint256 actorBalanceBefore = token.balanceOf(actor);

        vm.prank(actor);
        vault.redeem(shares, actor, actor);

        assertEq(vault.balanceOf(actor), 0, "Shares should be zero after full redeem");
        
        if (withdrawFee > 0) {
            assertEq(
                token.balanceOf(feeRecipient),
                feeRecipientBefore + expectedFee,
                "Withdraw fee not collected"
            );
        }
        
        assertEq(
            token.balanceOf(actor),
            actorBalanceBefore + expectedAssets - expectedFee,
            "Actor balance after withdraw incorrect"
        );
    }

    function testFuzz_SetFees(uint256 depositFee, uint256 withdrawFee, uint256 performanceFee) public {
        depositFee = bound(depositFee, 0, 1000);
        withdrawFee = bound(withdrawFee, 0, 1000);
        performanceFee = bound(performanceFee, 0, 1000);

        vm.startPrank(admin);
        vault.setDepositFee(depositFee);
        vault.setWithdrawFee(withdrawFee);
        vault.setPerformanceFee(performanceFee);
        vm.stopPrank();

        assertEq(vault.depositFee(), depositFee);
        assertEq(vault.withdrawFee(), withdrawFee);
        assertEq(vault.performanceFee(), performanceFee);
    }

    function testFuzz_RevertWhen_FeeExceedsMax(uint256 fee) public {
        fee = bound(fee, 1001, type(uint256).max);

        vm.expectRevert(abi.encodeWithSelector(FeeVault.FeeExceedsMax.selector, fee, 1000));
        vm.prank(admin);
        vault.setDepositFee(fee);
    }

    function testFuzz_RewardAccrual(uint96 depositAmount, uint256 rewardRate, uint256 timeElapsed) public {
        depositAmount = uint96(bound(depositAmount, 1e18, 1e27));
        rewardRate = bound(rewardRate, 1e15, 1e20);
        timeElapsed = bound(timeElapsed, 1, 365 days);

        address actor = actors[0];

        vm.prank(actor);
        vault.deposit(depositAmount, actor);

        vm.prank(admin);
        vault.setRewardRate(rewardRate);

        vm.prank(admin);
        vault.addRewards(1e30);

        vm.warp(block.timestamp + timeElapsed);

        uint256 earned = vault.earned(actor);
        assertGt(earned, 0, "Should have earned rewards");

        uint256 expectedRewards = (rewardRate * timeElapsed * 1e18) / vault.totalSupply();
        uint256 actualRewardsPerToken = vault.rewardPerToken();

        assertApproxEqRel(actualRewardsPerToken, expectedRewards, 1e15, "Reward per token calculation");
    }

    function testFuzz_MultipleDepositsAndWithdraws(
        uint96[5] memory amounts,
        bool[5] memory isDeposit
    ) public {
        for (uint256 i = 0; i < 5; i++) {
            amounts[i] = uint96(bound(amounts[i], 1e6, 1e24));
        }

        for (uint256 i = 0; i < 5; i++) {
            address actor = actors[i];

            if (isDeposit[i] || vault.balanceOf(actor) == 0) {
                vm.prank(actor);
                vault.deposit(amounts[i], actor);
            } else {
                uint256 shares = vault.balanceOf(actor);
                if (shares > 0) {
                    uint256 sharesToRedeem = shares / 2;
                    if (sharesToRedeem > 0) {
                        vm.prank(actor);
                        vault.redeem(sharesToRedeem, actor, actor);
                    }
                }
            }
        }

        uint256 totalShares = 0;
        for (uint256 i = 0; i < 5; i++) {
            totalShares += vault.balanceOf(actors[i]);
        }
        assertEq(totalShares, vault.totalSupply(), "Total shares mismatch");
    }

    function testFuzz_SharesConversion(uint96 assets) public {
        assets = uint96(bound(assets, 1, 1e27));
        
        address actor = actors[0];
        vm.prank(actor);
        vault.deposit(1e18, actor);

        uint256 shares = vault.previewDeposit(assets);
        uint256 assetsBack = vault.previewRedeem(shares);

        assertApproxEqAbs(assetsBack, assets, 1, "Asset conversion should be reversible");
    }
}

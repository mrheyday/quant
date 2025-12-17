// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test, console} from "forge-std/Test.sol";
import {FeeVault} from "../src/FeeVault.sol";
import {MockERC20} from "../src/mocks/MockERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract FeeVaultTest is Test {
    FeeVault public vault;
    MockERC20 public token;

    address public admin = makeAddr("admin");
    address public feeRecipient = makeAddr("feeRecipient");
    address public user1 = makeAddr("user1");
    address public user2 = makeAddr("user2");

    uint256 public constant INITIAL_BALANCE = 1000 ether;

    event DepositFeeUpdated(uint256 oldFee, uint256 newFee);
    event WithdrawFeeUpdated(uint256 oldFee, uint256 newFee);
    event FeesCollected(address indexed recipient, uint256 amount);
    event RewardsClaimed(address indexed user, uint256 amount);

    function setUp() public {
        token = new MockERC20("Test Token", "TEST", 18);
        vault = new FeeVault(
            IERC20(address(token)),
            "Fee Vault",
            "fVAULT",
            admin,
            feeRecipient
        );

        token.mint(user1, INITIAL_BALANCE);
        token.mint(user2, INITIAL_BALANCE);
        token.mint(admin, INITIAL_BALANCE);

        vm.prank(user1);
        token.approve(address(vault), type(uint256).max);
        vm.prank(user2);
        token.approve(address(vault), type(uint256).max);
        vm.prank(admin);
        token.approve(address(vault), type(uint256).max);
    }

    function test_Constructor_SetsCorrectValues() public view {
        assertEq(address(vault.asset()), address(token));
        assertEq(vault.feeRecipient(), feeRecipient);
        assertTrue(vault.hasRole(vault.DEFAULT_ADMIN_ROLE(), admin));
        assertTrue(vault.hasRole(vault.ADMIN_ROLE(), admin));
        assertTrue(vault.hasRole(vault.FEE_MANAGER_ROLE(), admin));
        assertTrue(vault.hasRole(vault.REWARDS_MANAGER_ROLE(), admin));
    }

    function test_RevertWhen_ConstructorZeroAdmin() public {
        vm.expectRevert(FeeVault.ZeroAddress.selector);
        new FeeVault(
            IERC20(address(token)),
            "Fee Vault",
            "fVAULT",
            address(0),
            feeRecipient
        );
    }

    function test_RevertWhen_ConstructorZeroFeeRecipient() public {
        vm.expectRevert(FeeVault.ZeroAddress.selector);
        new FeeVault(
            IERC20(address(token)),
            "Fee Vault",
            "fVAULT",
            admin,
            address(0)
        );
    }

    function test_Deposit_NoFee() public {
        uint256 depositAmount = 100 ether;

        vm.prank(user1);
        uint256 shares = vault.deposit(depositAmount, user1);

        assertEq(vault.balanceOf(user1), shares);
        assertEq(vault.totalAssets(), depositAmount);
        assertEq(token.balanceOf(address(vault)), depositAmount);
    }

    function test_Deposit_WithFee() public {
        uint256 depositFee = 100;
        vm.prank(admin);
        vault.setDepositFee(depositFee);

        uint256 depositAmount = 100 ether;
        uint256 expectedFee = (depositAmount * depositFee) / 10000;
        uint256 expectedDeposit = depositAmount - expectedFee;

        uint256 feeRecipientBalanceBefore = token.balanceOf(feeRecipient);

        vm.prank(user1);
        vault.deposit(depositAmount, user1);

        assertEq(vault.totalAssets(), expectedDeposit);
        assertEq(token.balanceOf(feeRecipient), feeRecipientBalanceBefore + expectedFee);
    }

    function test_Withdraw_NoFee() public {
        uint256 depositAmount = 100 ether;

        vm.prank(user1);
        vault.deposit(depositAmount, user1);

        uint256 shares = vault.balanceOf(user1);

        vm.prank(user1);
        vault.redeem(shares, user1, user1);

        assertEq(vault.balanceOf(user1), 0);
        assertEq(token.balanceOf(user1), INITIAL_BALANCE);
    }

    function test_Withdraw_WithFee() public {
        uint256 withdrawFee = 100;
        vm.prank(admin);
        vault.setWithdrawFee(withdrawFee);

        uint256 depositAmount = 100 ether;

        vm.prank(user1);
        vault.deposit(depositAmount, user1);

        uint256 shares = vault.balanceOf(user1);
        uint256 expectedFee = (depositAmount * withdrawFee) / 10000;

        uint256 feeRecipientBalanceBefore = token.balanceOf(feeRecipient);

        vm.prank(user1);
        vault.redeem(shares, user1, user1);

        assertEq(token.balanceOf(feeRecipient), feeRecipientBalanceBefore + expectedFee);
        assertEq(token.balanceOf(user1), INITIAL_BALANCE - expectedFee);
    }

    function test_SetDepositFee_Success() public {
        uint256 newFee = 500;

        vm.expectEmit(true, true, true, true);
        emit DepositFeeUpdated(0, newFee);

        vm.prank(admin);
        vault.setDepositFee(newFee);

        assertEq(vault.depositFee(), newFee);
    }

    function test_RevertWhen_SetDepositFeeExceedsMax() public {
        uint256 invalidFee = 1001;

        vm.expectRevert(abi.encodeWithSelector(FeeVault.FeeExceedsMax.selector, invalidFee, 1000));
        vm.prank(admin);
        vault.setDepositFee(invalidFee);
    }

    function test_RevertWhen_SetDepositFeeUnauthorized() public {
        vm.expectRevert();
        vm.prank(user1);
        vault.setDepositFee(100);
    }

    function test_SetWithdrawFee_Success() public {
        uint256 newFee = 500;

        vm.expectEmit(true, true, true, true);
        emit WithdrawFeeUpdated(0, newFee);

        vm.prank(admin);
        vault.setWithdrawFee(newFee);

        assertEq(vault.withdrawFee(), newFee);
    }

    function test_RevertWhen_SetWithdrawFeeExceedsMax() public {
        uint256 invalidFee = 1001;

        vm.expectRevert(abi.encodeWithSelector(FeeVault.FeeExceedsMax.selector, invalidFee, 1000));
        vm.prank(admin);
        vault.setWithdrawFee(invalidFee);
    }

    function test_SetFeeRecipient_Success() public {
        address newRecipient = makeAddr("newRecipient");

        vm.prank(admin);
        vault.setFeeRecipient(newRecipient);

        assertEq(vault.feeRecipient(), newRecipient);
    }

    function test_RevertWhen_SetFeeRecipientZeroAddress() public {
        vm.expectRevert(FeeVault.ZeroAddress.selector);
        vm.prank(admin);
        vault.setFeeRecipient(address(0));
    }

    function test_RewardDistribution() public {
        vm.prank(user1);
        vault.deposit(100 ether, user1);

        vm.prank(admin);
        vault.setRewardRate(1 ether);

        vm.warp(block.timestamp + 100);

        uint256 earnedRewards = vault.earned(user1);
        assertGt(earnedRewards, 0);
    }

    function test_ClaimRewards() public {
        vm.prank(user1);
        vault.deposit(100 ether, user1);

        vm.prank(admin);
        vault.setRewardRate(1 ether);

        vm.prank(admin);
        vault.addRewards(1000 ether);

        vm.warp(block.timestamp + 100);

        uint256 earnedBefore = vault.earned(user1);
        assertGt(earnedBefore, 0);

        vm.prank(user1);
        vault.claimRewards();

        assertEq(vault.earned(user1), 0);
    }

    function test_RevertWhen_ClaimZeroRewards() public {
        vm.prank(user1);
        vault.deposit(100 ether, user1);

        vm.expectRevert(FeeVault.InsufficientRewards.selector);
        vm.prank(user1);
        vault.claimRewards();
    }

    function test_RevertWhen_DepositZeroAmount() public {
        vm.expectRevert(FeeVault.ZeroAmount.selector);
        vm.prank(user1);
        vault.deposit(0, user1);
    }

    function test_RevertWhen_DepositToZeroAddress() public {
        vm.expectRevert(FeeVault.ZeroAddress.selector);
        vm.prank(user1);
        vault.deposit(100 ether, address(0));
    }

    function test_GetVaultStats() public {
        vm.prank(user1);
        vault.deposit(100 ether, user1);

        (
            uint256 totalAssets_,
            uint256 totalSupply_,
            uint256 totalDeposited_,
            uint256 totalWithdrawn_,
            uint256 totalRewardsDistributed_
        ) = vault.getVaultStats();

        assertEq(totalAssets_, 100 ether);
        assertEq(totalSupply_, vault.totalSupply());
        assertEq(totalDeposited_, 100 ether);
        assertEq(totalWithdrawn_, 0);
        assertEq(totalRewardsDistributed_, 0);
    }

    function test_MultipleUsersDeposit() public {
        vm.prank(user1);
        vault.deposit(100 ether, user1);

        vm.prank(user2);
        vault.deposit(200 ether, user2);

        assertEq(vault.totalAssets(), 300 ether);
        assertGt(vault.balanceOf(user2), vault.balanceOf(user1));
    }

    function test_AddRewards() public {
        vm.prank(admin);
        vault.addRewards(100 ether);

        assertEq(token.balanceOf(address(vault)), 100 ether);
    }

    function test_RevertWhen_AddZeroRewards() public {
        vm.expectRevert(FeeVault.ZeroAmount.selector);
        vm.prank(admin);
        vault.addRewards(0);
    }

    function test_PreviewDeposit_MatchesActualDeposit() public {
        uint256 depositFeeAmount = 100;
        vm.prank(admin);
        vault.setDepositFee(depositFeeAmount);

        uint256 assets = 100 ether;
        uint256 previewedShares = vault.previewDeposit(assets);

        vm.prank(user1);
        uint256 actualShares = vault.deposit(assets, user1);

        assertEq(previewedShares, actualShares, "Preview should match actual deposit");
    }

    function test_PreviewRedeem_MatchesActualRedeem() public {
        uint256 withdrawFeeAmount = 100;
        vm.prank(admin);
        vault.setWithdrawFee(withdrawFeeAmount);

        vm.prank(user1);
        vault.deposit(100 ether, user1);

        uint256 shares = vault.balanceOf(user1);
        uint256 previewedAssets = vault.previewRedeem(shares);

        uint256 balanceBefore = token.balanceOf(user1);
        vm.prank(user1);
        vault.redeem(shares, user1, user1);
        uint256 balanceAfter = token.balanceOf(user1);

        assertEq(previewedAssets, balanceAfter - balanceBefore, "Preview should match actual redeem");
    }

    function test_PreviewMint_AccountsForFees() public {
        uint256 depositFeeAmount = 100;
        vm.prank(admin);
        vault.setDepositFee(depositFeeAmount);

        uint256 sharesToMint = 50 ether;
        uint256 previewedAssets = vault.previewMint(sharesToMint);

        uint256 expectedAssetsWithoutFee = vault.convertToAssets(sharesToMint);
        uint256 expectedAssetsWithFee = (expectedAssetsWithoutFee * 10000) / (10000 - depositFeeAmount);

        assertApproxEqRel(previewedAssets, expectedAssetsWithFee, 1e15, "Preview mint should account for fee");
    }

    function test_PreviewWithdraw_AccountsForFees() public {
        uint256 withdrawFeeAmount = 100;
        vm.prank(admin);
        vault.setWithdrawFee(withdrawFeeAmount);

        vm.prank(user1);
        vault.deposit(100 ether, user1);

        uint256 assetsToWithdraw = 50 ether;
        uint256 previewedShares = vault.previewWithdraw(assetsToWithdraw);

        assertGt(previewedShares, 0, "Should require shares to withdraw");
    }
}

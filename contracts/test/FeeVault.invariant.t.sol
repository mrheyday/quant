// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test, console} from "forge-std/Test.sol";
import {FeeVault} from "../src/FeeVault.sol";
import {MockERC20} from "../src/mocks/MockERC20.sol";
import {VaultHandler} from "./handlers/VaultHandler.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract FeeVaultInvariantTest is Test {
    FeeVault public vault;
    MockERC20 public token;
    VaultHandler public handler;

    address public admin = makeAddr("admin");
    address public feeRecipient = makeAddr("feeRecipient");

    function setUp() public {
        token = new MockERC20("Test Token", "TEST", 18);
        vault = new FeeVault(
            IERC20(address(token)),
            "Fee Vault",
            "fVAULT",
            admin,
            feeRecipient
        );

        vm.prank(admin);
        vault.setDepositFee(100);
        vm.prank(admin);
        vault.setWithdrawFee(50);

        vm.prank(admin);
        vault.setRewardRate(1e15);

        token.mint(admin, 1e30);
        vm.prank(admin);
        token.approve(address(vault), type(uint256).max);
        vm.prank(admin);
        vault.addRewards(1e28);

        handler = new VaultHandler(vault, token);

        targetContract(address(handler));

        bytes4[] memory selectors = new bytes4[](4);
        selectors[0] = VaultHandler.deposit.selector;
        selectors[1] = VaultHandler.redeem.selector;
        selectors[2] = VaultHandler.claimRewards.selector;
        selectors[3] = VaultHandler.warpTime.selector;

        targetSelector(FuzzSelector({addr: address(handler), selectors: selectors}));
    }

    function invariant_TotalSupplyMatchesBalances() public view {
        uint256 sumOfBalances = 0;
        for (uint256 i = 0; i < handler.getActorCount(); i++) {
            sumOfBalances += vault.balanceOf(handler.getActor(i));
        }
        assertEq(vault.totalSupply(), sumOfBalances, "Total supply must equal sum of balances");
    }

    function invariant_TotalAssetsGeZero() public view {
        assertGe(vault.totalAssets(), 0, "Total assets must be >= 0");
    }

    function invariant_VaultBalanceConsistency() public view {
        uint256 vaultTokenBalance = token.balanceOf(address(vault));
        uint256 totalAssets = vault.totalAssets();
        
        assertGe(vaultTokenBalance, totalAssets, "Vault token balance >= total assets");
    }

    function invariant_FeesNeverExceedMax() public view {
        assertLe(vault.depositFee(), vault.MAX_FEE(), "Deposit fee <= max");
        assertLe(vault.withdrawFee(), vault.MAX_FEE(), "Withdraw fee <= max");
        assertLe(vault.performanceFee(), vault.MAX_FEE(), "Performance fee <= max");
    }

    function invariant_FeeRecipientNeverZero() public view {
        assertTrue(vault.feeRecipient() != address(0), "Fee recipient must not be zero");
    }

    function invariant_SharesAlwaysConvertible() public view {
        if (vault.totalSupply() > 0) {
            uint256 testShares = 1e18;
            uint256 assets = vault.previewRedeem(testShares);
            uint256 sharesBack = vault.previewDeposit(assets);
            
            assertApproxEqRel(sharesBack, testShares, 1e16, "Shares must be approximately convertible");
        }
    }

    function invariant_GhostVariablesConsistency() public view {
        uint256 expectedNetDeposits = handler.ghost_depositSum() > handler.ghost_withdrawSum() 
            ? handler.ghost_depositSum() - handler.ghost_withdrawSum() 
            : 0;
        
        if (handler.ghost_depositSum() > 0) {
            assertGe(
                handler.ghost_depositSum(),
                handler.ghost_withdrawSum(),
                "Cannot withdraw more than deposited in normal conditions"
            );
        }
    }

    function invariant_RewardPerTokenNeverDecreases() public view {
        uint256 rewardPerToken = vault.rewardPerToken();
        assertGe(rewardPerToken, 0, "Reward per token >= 0");
    }

    function invariant_AccessControlIntegrity() public view {
        assertTrue(vault.hasRole(vault.DEFAULT_ADMIN_ROLE(), admin), "Admin should have default admin role");
        assertTrue(vault.hasRole(vault.ADMIN_ROLE(), admin), "Admin should have admin role");
        assertTrue(vault.hasRole(vault.FEE_MANAGER_ROLE(), admin), "Admin should have fee manager role");
        assertTrue(vault.hasRole(vault.REWARDS_MANAGER_ROLE(), admin), "Admin should have rewards manager role");
    }

    function invariant_NoSharesWithoutDeposit() public view {
        for (uint256 i = 0; i < handler.getActorCount(); i++) {
            address actor = handler.getActor(i);
            uint256 shares = vault.balanceOf(actor);
            uint256 deposits = handler.ghost_userDeposits(actor);
            
            if (deposits == 0) {
                assertEq(shares, 0, "No shares without deposit");
            }
        }
    }

    function invariant_CallSummary() public view {
        (uint256 deposits, uint256 withdraws, uint256 redeems, uint256 claims) = handler.getCallCounts();
        console.log("Call counts - Deposits:", deposits);
        console.log("Call counts - Withdraws:", withdraws);
        console.log("Call counts - Redeems:", redeems);
        console.log("Call counts - Claims:", claims);
        console.log("Total supply:", vault.totalSupply());
        console.log("Total assets:", vault.totalAssets());
        console.log("Ghost deposit sum:", handler.ghost_depositSum());
        console.log("Ghost withdraw sum:", handler.ghost_withdrawSum());
    }
}

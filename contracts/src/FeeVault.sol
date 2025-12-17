// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {ERC4626} from "@openzeppelin/contracts/token/ERC20/extensions/ERC4626.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {Math} from "@openzeppelin/contracts/utils/math/Math.sol";

contract FeeVault is ERC4626, AccessControl, ReentrancyGuard {
    using SafeERC20 for IERC20;
    using Math for uint256;

    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant FEE_MANAGER_ROLE = keccak256("FEE_MANAGER_ROLE");
    bytes32 public constant REWARDS_MANAGER_ROLE = keccak256("REWARDS_MANAGER_ROLE");

    uint256 public constant MAX_FEE = 1000;
    uint256 public constant FEE_DENOMINATOR = 10000;

    uint256 public depositFee;
    uint256 public withdrawFee;
    uint256 public performanceFee;

    address public feeRecipient;

    uint256 public rewardRate;
    uint256 public lastRewardTime;
    uint256 public rewardPerTokenStored;
    uint256 public totalRewardsDistributed;

    mapping(address => uint256) public userRewardPerTokenPaid;
    mapping(address => uint256) public rewards;

    uint256 public totalDeposited;
    uint256 public totalWithdrawn;

    event DepositFeeUpdated(uint256 oldFee, uint256 newFee);
    event WithdrawFeeUpdated(uint256 oldFee, uint256 newFee);
    event PerformanceFeeUpdated(uint256 oldFee, uint256 newFee);
    event FeeRecipientUpdated(address oldRecipient, address newRecipient);
    event FeesCollected(address indexed recipient, uint256 amount);
    event RewardRateUpdated(uint256 oldRate, uint256 newRate);
    event RewardsClaimed(address indexed user, uint256 amount);
    event RewardsAdded(uint256 amount);

    error FeeExceedsMax(uint256 fee, uint256 maxFee);
    error ZeroAddress();
    error ZeroAmount();
    error InsufficientRewards();

    constructor(
        IERC20 asset_,
        string memory name_,
        string memory symbol_,
        address admin_,
        address feeRecipient_
    ) ERC4626(asset_) ERC20(name_, symbol_) {
        if (admin_ == address(0)) revert ZeroAddress();
        if (feeRecipient_ == address(0)) revert ZeroAddress();

        _grantRole(DEFAULT_ADMIN_ROLE, admin_);
        _grantRole(ADMIN_ROLE, admin_);
        _grantRole(FEE_MANAGER_ROLE, admin_);
        _grantRole(REWARDS_MANAGER_ROLE, admin_);

        feeRecipient = feeRecipient_;
        lastRewardTime = block.timestamp;
    }

    modifier updateReward(address account) {
        rewardPerTokenStored = rewardPerToken();
        lastRewardTime = block.timestamp;
        if (account != address(0)) {
            rewards[account] = earned(account);
            userRewardPerTokenPaid[account] = rewardPerTokenStored;
        }
        _;
    }

    function rewardPerToken() public view returns (uint256) {
        if (totalSupply() == 0) {
            return rewardPerTokenStored;
        }
        return rewardPerTokenStored + 
            ((block.timestamp - lastRewardTime) * rewardRate * 1e18) / totalSupply();
    }

    function earned(address account) public view returns (uint256) {
        return (balanceOf(account) * (rewardPerToken() - userRewardPerTokenPaid[account])) / 1e18 
            + rewards[account];
    }

    function _assetsAfterDepositFee(uint256 assets) internal view returns (uint256) {
        return assets - (assets * depositFee) / FEE_DENOMINATOR;
    }

    function _assetsAfterWithdrawFee(uint256 assets) internal view returns (uint256) {
        return assets - (assets * withdrawFee) / FEE_DENOMINATOR;
    }

    function previewDeposit(uint256 assets) public view virtual override returns (uint256) {
        return convertToShares(_assetsAfterDepositFee(assets));
    }

    function previewMint(uint256 shares) public view virtual override returns (uint256) {
        uint256 assets = super.previewMint(shares);
        if (depositFee == 0) return assets;
        return (assets * FEE_DENOMINATOR + FEE_DENOMINATOR - depositFee - 1) / (FEE_DENOMINATOR - depositFee);
    }

    function previewWithdraw(uint256 assets) public view virtual override returns (uint256) {
        if (withdrawFee == 0) return super.previewWithdraw(assets);
        uint256 grossAssets = (assets * FEE_DENOMINATOR + FEE_DENOMINATOR - withdrawFee - 1) / (FEE_DENOMINATOR - withdrawFee);
        return super.previewWithdraw(grossAssets);
    }

    function previewRedeem(uint256 shares) public view virtual override returns (uint256) {
        return _assetsAfterWithdrawFee(super.previewRedeem(shares));
    }

    function maxDeposit(address) public view virtual override returns (uint256) {
        return type(uint256).max;
    }

    function maxMint(address) public view virtual override returns (uint256) {
        return type(uint256).max;
    }

    function deposit(uint256 assets, address receiver) 
        public 
        virtual 
        override 
        nonReentrant 
        updateReward(receiver) 
        returns (uint256) 
    {
        if (assets == 0) revert ZeroAmount();
        if (receiver == address(0)) revert ZeroAddress();

        uint256 fee = (assets * depositFee) / FEE_DENOMINATOR;
        uint256 assetsAfterFee = assets - fee;
        uint256 shares = convertToShares(assetsAfterFee);

        IERC20(asset()).safeTransferFrom(msg.sender, address(this), assetsAfterFee);
        
        if (fee > 0) {
            IERC20(asset()).safeTransferFrom(msg.sender, feeRecipient, fee);
            emit FeesCollected(feeRecipient, fee);
        }

        _mint(receiver, shares);
        totalDeposited += assetsAfterFee;

        emit Deposit(msg.sender, receiver, assetsAfterFee, shares);
        return shares;
    }

    function mint(uint256 shares, address receiver) 
        public 
        virtual 
        override 
        nonReentrant 
        updateReward(receiver) 
        returns (uint256) 
    {
        if (shares == 0) revert ZeroAmount();
        if (receiver == address(0)) revert ZeroAddress();

        uint256 assetsNeeded = convertToAssets(shares);
        uint256 fee = 0;
        if (depositFee > 0) {
            fee = (assetsNeeded * depositFee) / (FEE_DENOMINATOR - depositFee);
        }
        uint256 totalAssets = assetsNeeded + fee;

        IERC20(asset()).safeTransferFrom(msg.sender, address(this), assetsNeeded);
        
        if (fee > 0) {
            IERC20(asset()).safeTransferFrom(msg.sender, feeRecipient, fee);
            emit FeesCollected(feeRecipient, fee);
        }

        _mint(receiver, shares);
        totalDeposited += assetsNeeded;

        emit Deposit(msg.sender, receiver, assetsNeeded, shares);
        return totalAssets;
    }

    function withdraw(uint256 assets, address receiver, address owner) 
        public 
        virtual 
        override 
        nonReentrant 
        updateReward(owner) 
        returns (uint256) 
    {
        if (assets == 0) revert ZeroAmount();
        if (receiver == address(0)) revert ZeroAddress();

        uint256 grossAssets = assets;
        if (withdrawFee > 0) {
            grossAssets = (assets * FEE_DENOMINATOR + FEE_DENOMINATOR - withdrawFee - 1) / (FEE_DENOMINATOR - withdrawFee);
        }
        
        uint256 shares = convertToShares(grossAssets);
        
        if (msg.sender != owner) {
            _spendAllowance(owner, msg.sender, shares);
        }

        _burn(owner, shares);

        uint256 fee = grossAssets - assets;
        if (fee > 0) {
            IERC20(asset()).safeTransfer(feeRecipient, fee);
            emit FeesCollected(feeRecipient, fee);
        }
        
        IERC20(asset()).safeTransfer(receiver, assets);
        totalWithdrawn += grossAssets;

        emit Withdraw(msg.sender, receiver, owner, assets, shares);
        return shares;
    }

    function redeem(uint256 shares, address receiver, address owner) 
        public 
        virtual 
        override 
        nonReentrant 
        updateReward(owner) 
        returns (uint256) 
    {
        if (shares == 0) revert ZeroAmount();
        if (receiver == address(0)) revert ZeroAddress();

        if (msg.sender != owner) {
            _spendAllowance(owner, msg.sender, shares);
        }

        uint256 assets = convertToAssets(shares);
        uint256 fee = (assets * withdrawFee) / FEE_DENOMINATOR;
        uint256 assetsAfterFee = assets - fee;

        _burn(owner, shares);

        if (fee > 0) {
            IERC20(asset()).safeTransfer(feeRecipient, fee);
            emit FeesCollected(feeRecipient, fee);
        }
        
        IERC20(asset()).safeTransfer(receiver, assetsAfterFee);
        totalWithdrawn += assets;

        emit Withdraw(msg.sender, receiver, owner, assetsAfterFee, shares);
        return assetsAfterFee;
    }

    function claimRewards() external nonReentrant updateReward(msg.sender) returns (uint256) {
        uint256 reward = rewards[msg.sender];
        if (reward == 0) revert InsufficientRewards();
        
        rewards[msg.sender] = 0;
        totalRewardsDistributed += reward;
        IERC20(asset()).safeTransfer(msg.sender, reward);
        
        emit RewardsClaimed(msg.sender, reward);
        return reward;
    }

    function addRewards(uint256 amount) external onlyRole(REWARDS_MANAGER_ROLE) updateReward(address(0)) {
        if (amount == 0) revert ZeroAmount();
        IERC20(asset()).safeTransferFrom(msg.sender, address(this), amount);
        emit RewardsAdded(amount);
    }

    function setRewardRate(uint256 newRate) external onlyRole(REWARDS_MANAGER_ROLE) updateReward(address(0)) {
        uint256 oldRate = rewardRate;
        rewardRate = newRate;
        emit RewardRateUpdated(oldRate, newRate);
    }

    function setDepositFee(uint256 newFee) external onlyRole(FEE_MANAGER_ROLE) {
        if (newFee > MAX_FEE) revert FeeExceedsMax(newFee, MAX_FEE);
        uint256 oldFee = depositFee;
        depositFee = newFee;
        emit DepositFeeUpdated(oldFee, newFee);
    }

    function setWithdrawFee(uint256 newFee) external onlyRole(FEE_MANAGER_ROLE) {
        if (newFee > MAX_FEE) revert FeeExceedsMax(newFee, MAX_FEE);
        uint256 oldFee = withdrawFee;
        withdrawFee = newFee;
        emit WithdrawFeeUpdated(oldFee, newFee);
    }

    function setPerformanceFee(uint256 newFee) external onlyRole(FEE_MANAGER_ROLE) {
        if (newFee > MAX_FEE) revert FeeExceedsMax(newFee, MAX_FEE);
        uint256 oldFee = performanceFee;
        performanceFee = newFee;
        emit PerformanceFeeUpdated(oldFee, newFee);
    }

    function setFeeRecipient(address newRecipient) external onlyRole(ADMIN_ROLE) {
        if (newRecipient == address(0)) revert ZeroAddress();
        address oldRecipient = feeRecipient;
        feeRecipient = newRecipient;
        emit FeeRecipientUpdated(oldRecipient, newRecipient);
    }

    function getVaultStats() external view returns (
        uint256 totalAssets_,
        uint256 totalSupply_,
        uint256 totalDeposited_,
        uint256 totalWithdrawn_,
        uint256 totalRewardsDistributed_
    ) {
        return (
            totalAssets(),
            totalSupply(),
            totalDeposited,
            totalWithdrawn,
            totalRewardsDistributed
        );
    }
}

"""
Reinforcement Learning Engine
AI learning from trade outcomes using Q-learning.
"""

import asyncio
import logging
import random
import numpy as np
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class State:
    """Represents market state for RL."""
    price_momentum: float
    volatility: float
    liquidity_score: float
    gas_price: float
    opportunity_score: float
    
    def to_array(self) -> np.ndarray:
        return np.array([
            self.price_momentum,
            self.volatility,
            self.liquidity_score,
            self.gas_price,
            self.opportunity_score
        ])


@dataclass
class Experience:
    """Single experience tuple for replay buffer."""
    state: np.ndarray
    action: int
    reward: float
    next_state: np.ndarray
    done: bool


class SimpleQNetwork:
    """Simple Q-network implementation using numpy."""
    
    def __init__(self, state_size: int, action_size: int, learning_rate: float = 0.001):
        self.state_size = state_size
        self.action_size = action_size
        self.learning_rate = learning_rate
        
        # Initialize weights
        self.weights1 = np.random.randn(state_size, 64) * 0.1
        self.bias1 = np.zeros(64)
        self.weights2 = np.random.randn(64, 32) * 0.1
        self.bias2 = np.zeros(32)
        self.weights3 = np.random.randn(32, action_size) * 0.1
        self.bias3 = np.zeros(action_size)
    
    def predict(self, state: np.ndarray) -> np.ndarray:
        """Forward pass through the network."""
        if state.ndim == 1:
            state = state.reshape(1, -1)
        
        # Layer 1
        h1 = np.maximum(0, np.dot(state, self.weights1) + self.bias1)  # ReLU
        # Layer 2
        h2 = np.maximum(0, np.dot(h1, self.weights2) + self.bias2)  # ReLU
        # Output layer
        output = np.dot(h2, self.weights3) + self.bias3
        
        return output.flatten() if output.shape[0] == 1 else output
    
    def fit(self, state: np.ndarray, target: np.ndarray, verbose: int = 0):
        """Simple gradient descent update."""
        if state.ndim == 1:
            state = state.reshape(1, -1)
        if target.ndim == 1:
            target = target.reshape(1, -1)
        
        # Forward pass
        h1 = np.maximum(0, np.dot(state, self.weights1) + self.bias1)
        h2 = np.maximum(0, np.dot(h1, self.weights2) + self.bias2)
        output = np.dot(h2, self.weights3) + self.bias3
        
        # Backward pass (simplified)
        error = output - target
        
        # Update output layer
        d_weights3 = np.dot(h2.T, error) * self.learning_rate
        self.weights3 -= d_weights3
        self.bias3 -= np.mean(error, axis=0) * self.learning_rate
        
        # Update hidden layer 2
        d_h2 = np.dot(error, self.weights3.T) * (h2 > 0)
        d_weights2 = np.dot(h1.T, d_h2) * self.learning_rate
        self.weights2 -= d_weights2
        self.bias2 -= np.mean(d_h2, axis=0) * self.learning_rate
        
        # Update hidden layer 1
        d_h1 = np.dot(d_h2, self.weights2.T) * (h1 > 0)
        d_weights1 = np.dot(state.T, d_h1) * self.learning_rate
        self.weights1 -= d_weights1
        self.bias1 -= np.mean(d_h1, axis=0) * self.learning_rate


class AILearningEngine:
    """Reinforcement learning engine for trading decisions."""
    
    def __init__(self):
        self.state_size = 5  # State dimensions
        self.action_size = 4  # Actions: hold, buy, sell, arbitrage
        self.q_network = self.build_q_network()
        self.target_network = self.build_q_network()
        self.experience_replay: deque = deque(maxlen=10000)
        self.discount_factor: float = 0.95
        self.epsilon: float = 1.0  # Exploration rate
        self.epsilon_min: float = 0.01
        self.epsilon_decay: float = 0.995
        self.batch_size: int = 64
        self.training_count: int = 0
        self.status: str = "initialized"
        
        # Performance tracking
        self.total_reward: float = 0.0
        self.episode_rewards: List[float] = []
    
    async def initialize(self):
        """Initialize the learning engine."""
        logger.info("Initializing AI Learning Engine...")
        self.status = "active"
        return True
    
    def build_q_network(self) -> SimpleQNetwork:
        """Build the Q-network."""
        return SimpleQNetwork(
            state_size=self.state_size,
            action_size=self.action_size,
            learning_rate=0.001
        )
    
    def select_action(self, state: State) -> int:
        """Select action using epsilon-greedy policy."""
        if random.random() < self.epsilon:
            return random.randint(0, self.action_size - 1)
        
        q_values = self.q_network.predict(state.to_array())
        return int(np.argmax(q_values))
    
    async def learn_from_execution(
        self, 
        state: State, 
        action: int, 
        reward: float, 
        next_state: State,
        done: bool = False
    ):
        """Learn from a single execution experience."""
        # Store experience for replay
        experience = Experience(
            state=state.to_array(),
            action=action,
            reward=reward,
            next_state=next_state.to_array(),
            done=done
        )
        self.experience_replay.append(experience)
        
        # Track rewards
        self.total_reward += reward
        
        # Periodic retraining
        if len(self.experience_replay) >= self.batch_size:
            if len(self.experience_replay) % 100 == 0:
                await self.retrain_q_network()
    
    async def retrain_q_network(self):
        """Retrain AI model with accumulated experience."""
        if len(self.experience_replay) < self.batch_size:
            return
        
        # Sample random batch
        batch = random.sample(list(self.experience_replay), self.batch_size)
        
        for exp in batch:
            # Current Q values
            current_q = self.q_network.predict(exp.state)
            
            # Target Q value
            if exp.done:
                target_q = exp.reward
            else:
                next_q = self.target_network.predict(exp.next_state)
                target_q = exp.reward + self.discount_factor * np.max(next_q)
            
            # Update Q value for the taken action
            target = current_q.copy()
            target[exp.action] = target_q
            
            # Train the network
            self.q_network.fit(exp.state, target, verbose=0)
        
        self.training_count += 1
        
        # Decay exploration rate
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
        
        # Update target network periodically
        if self.training_count % 10 == 0:
            self.update_target_network()
        
        logger.info(f"Training complete. Count: {self.training_count}, Epsilon: {self.epsilon:.4f}")
    
    def update_target_network(self):
        """Copy weights from Q-network to target network."""
        self.target_network.weights1 = self.q_network.weights1.copy()
        self.target_network.bias1 = self.q_network.bias1.copy()
        self.target_network.weights2 = self.q_network.weights2.copy()
        self.target_network.bias2 = self.q_network.bias2.copy()
        self.target_network.weights3 = self.q_network.weights3.copy()
        self.target_network.bias3 = self.q_network.bias3.copy()
    
    def get_q_values(self, state: State) -> Dict[str, float]:
        """Get Q-values for all actions in a state."""
        q_values = self.q_network.predict(state.to_array())
        actions = ["hold", "buy", "sell", "arbitrage"]
        return {action: float(q_values[i]) for i, action in enumerate(actions)}
    
    def get_status(self) -> Dict[str, Any]:
        """Get learning engine status."""
        return {
            "status": self.status,
            "experience_buffer_size": len(self.experience_replay),
            "training_count": self.training_count,
            "epsilon": self.epsilon,
            "total_reward": self.total_reward,
            "discount_factor": self.discount_factor
        }

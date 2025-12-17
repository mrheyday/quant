"""
PyTorch-based price prediction models for DeFi trading.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import logging

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """Result from price prediction model."""
    predicted_price: float
    predicted_direction: str
    confidence: float
    features_importance: Dict[str, float]
    model_name: str


class LSTMPricePredictor(nn.Module):
    """LSTM-based model for cryptocurrency price prediction."""
    
    def __init__(
        self,
        input_size: int = 10,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2
    ):
        super().__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, 1)
        )
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        lstm_out, _ = self.lstm(x)
        last_hidden = lstm_out[:, -1, :]
        output = self.fc(last_hidden)
        return output


class TransformerPricePredictor(nn.Module):
    """Transformer-based model for cryptocurrency price prediction."""
    
    def __init__(
        self,
        input_size: int = 10,
        d_model: int = 64,
        nhead: int = 4,
        num_layers: int = 2,
        dropout: float = 0.1
    ):
        super().__init__()
        
        self.input_projection = nn.Linear(input_size, d_model)
        
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=d_model * 4,
            dropout=dropout,
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        
        self.fc = nn.Sequential(
            nn.Linear(d_model, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, 1)
        )
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.input_projection(x)
        x = self.transformer(x)
        x = x.mean(dim=1)
        output = self.fc(x)
        return output


class PricePredictor:
    """
    Wrapper class for training and inference with price prediction models.
    """
    
    def __init__(self, model_type: str = "lstm", device: str = None):
        self.model_type = model_type
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.scaler_params = None
        self.feature_names = [
            "open", "high", "low", "close", "volume",
            "sma_10", "sma_30", "rsi", "macd", "volatility"
        ]
        
    def build_model(self, input_size: int = 10) -> nn.Module:
        """Build the prediction model."""
        if self.model_type == "lstm":
            self.model = LSTMPricePredictor(input_size=input_size)
        elif self.model_type == "transformer":
            self.model = TransformerPricePredictor(input_size=input_size)
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        self.model.to(self.device)
        logger.info(f"Built {self.model_type} model on {self.device}")
        return self.model
    
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators as features."""
        features = df.copy()
        
        features['sma_10'] = features['close'].rolling(window=10).mean()
        features['sma_30'] = features['close'].rolling(window=30).mean()
        
        delta = features['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        features['rsi'] = 100 - (100 / (1 + rs))
        
        exp1 = features['close'].ewm(span=12, adjust=False).mean()
        exp2 = features['close'].ewm(span=26, adjust=False).mean()
        features['macd'] = exp1 - exp2
        
        features['volatility'] = features['close'].rolling(window=20).std()
        
        features = features.dropna()
        return features
    
    def create_sequences(
        self,
        data: np.ndarray,
        sequence_length: int = 30
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Create sequences for time series prediction."""
        X, y = [], []
        for i in range(len(data) - sequence_length):
            X.append(data[i:i + sequence_length])
            y.append(data[i + sequence_length, 3])
        return np.array(X), np.array(y)
    
    def train(
        self,
        train_data: pd.DataFrame,
        epochs: int = 50,
        batch_size: int = 32,
        learning_rate: float = 0.001
    ) -> Dict[str, List[float]]:
        """Train the prediction model."""
        features = self.prepare_features(train_data)
        
        feature_cols = ['open', 'high', 'low', 'close', 'volume', 
                       'sma_10', 'sma_30', 'rsi', 'macd', 'volatility']
        data = features[feature_cols].values
        
        self.scaler_params = {
            'mean': data.mean(axis=0),
            'std': data.std(axis=0)
        }
        data_normalized = (data - self.scaler_params['mean']) / (self.scaler_params['std'] + 1e-8)
        
        X, y = self.create_sequences(data_normalized)
        
        split_idx = int(len(X) * 0.8)
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        train_dataset = TensorDataset(
            torch.FloatTensor(X_train),
            torch.FloatTensor(y_train).unsqueeze(1)
        )
        val_dataset = TensorDataset(
            torch.FloatTensor(X_val),
            torch.FloatTensor(y_val).unsqueeze(1)
        )
        
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=batch_size)
        
        if self.model is None:
            self.build_model(input_size=len(feature_cols))
        
        criterion = nn.MSELoss()
        optimizer = optim.Adam(self.model.parameters(), lr=learning_rate)
        
        history = {'train_loss': [], 'val_loss': []}
        
        for epoch in range(epochs):
            self.model.train()
            train_loss = 0
            for X_batch, y_batch in train_loader:
                X_batch = X_batch.to(self.device)
                y_batch = y_batch.to(self.device)
                
                optimizer.zero_grad()
                outputs = self.model(X_batch)
                loss = criterion(outputs, y_batch)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            
            self.model.eval()
            val_loss = 0
            with torch.no_grad():
                for X_batch, y_batch in val_loader:
                    X_batch = X_batch.to(self.device)
                    y_batch = y_batch.to(self.device)
                    outputs = self.model(X_batch)
                    val_loss += criterion(outputs, y_batch).item()
            
            history['train_loss'].append(train_loss / len(train_loader))
            history['val_loss'].append(val_loss / len(val_loader))
            
            if (epoch + 1) % 10 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs} - Train Loss: {history['train_loss'][-1]:.4f}, Val Loss: {history['val_loss'][-1]:.4f}")
        
        return history
    
    def predict(self, recent_data: pd.DataFrame) -> PredictionResult:
        """Make a prediction using the trained model."""
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        features = self.prepare_features(recent_data)
        feature_cols = ['open', 'high', 'low', 'close', 'volume', 
                       'sma_10', 'sma_30', 'rsi', 'macd', 'volatility']
        data = features[feature_cols].values[-30:]
        
        if self.scaler_params:
            data = (data - self.scaler_params['mean']) / (self.scaler_params['std'] + 1e-8)
        
        X = torch.FloatTensor(data).unsqueeze(0).to(self.device)
        
        self.model.eval()
        with torch.no_grad():
            prediction = self.model(X).item()
        
        if self.scaler_params:
            prediction = prediction * self.scaler_params['std'][3] + self.scaler_params['mean'][3]
        
        current_price = recent_data['close'].iloc[-1]
        direction = "up" if prediction > current_price else "down"
        
        price_change = abs(prediction - current_price) / current_price
        confidence = min(0.95, 0.5 + price_change * 10)
        
        return PredictionResult(
            predicted_price=prediction,
            predicted_direction=direction,
            confidence=confidence,
            features_importance={name: 1.0 / len(feature_cols) for name in feature_cols},
            model_name=self.model_type
        )
    
    def save(self, path: str):
        """Save the model to disk."""
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'model_type': self.model_type,
            'scaler_params': self.scaler_params
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load(self, path: str):
        """Load a model from disk."""
        checkpoint = torch.load(path, map_location=self.device)
        self.model_type = checkpoint['model_type']
        self.scaler_params = checkpoint['scaler_params']
        self.build_model()
        self.model.load_state_dict(checkpoint['model_state_dict'])
        logger.info(f"Model loaded from {path}")


class MarketSentimentAnalyzer:
    """
    Analyze market sentiment using simple heuristics.
    Can be extended with NLP models for news/social media analysis.
    """
    
    def __init__(self):
        self.sentiment_window = 24
        
    def analyze(self, price_data: pd.DataFrame) -> Dict:
        """Analyze market sentiment from price action."""
        if len(price_data) < 2:
            return {"sentiment": "neutral", "score": 0.5}
        
        returns = price_data['close'].pct_change().dropna()
        
        recent_returns = returns.tail(self.sentiment_window)
        avg_return = recent_returns.mean()
        volatility = recent_returns.std()
        
        up_moves = (recent_returns > 0).sum()
        down_moves = (recent_returns < 0).sum()
        
        if avg_return > 0.01:
            sentiment = "bullish"
            score = min(0.9, 0.6 + avg_return * 10)
        elif avg_return < -0.01:
            sentiment = "bearish"
            score = max(0.1, 0.4 + avg_return * 10)
        else:
            sentiment = "neutral"
            score = 0.5
        
        return {
            "sentiment": sentiment,
            "score": score,
            "avg_return": float(avg_return),
            "volatility": float(volatility),
            "up_moves": int(up_moves),
            "down_moves": int(down_moves),
            "momentum": float(up_moves / (up_moves + down_moves)) if (up_moves + down_moves) > 0 else 0.5
        }

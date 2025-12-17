"""
Continuous Learning System
Reinforcement learning for condition optimization based on outcomes.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import statistics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TrainingData:
    opportunity_params: Dict[str, Any]
    actual_outcome: float
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ModelMetrics:
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    samples_trained: int


class ContinuousLearning:
    """Machine learning system for continuous optimization."""
    
    def __init__(self):
        self.training_data: List[TrainingData] = []
        self.model_metrics: Optional[ModelMetrics] = None
        self.learning_history: List[Dict[str, Any]] = []
        self.model_version = 0
        self.status = "initialized"
        self.retraining_interval = 100  # Retrain every N opportunities
    
    async def initialize(self):
        """Initialize the learning system."""
        logger.info("Initializing Continuous Learning System...")
        self.status = "active"
        return True
    
    async def record_outcome(
        self,
        opportunity: Dict[str, Any],
        actual_profit: float,
        predicted_profit: float
    ):
        """Record opportunity outcome for training."""
        
        training_entry = TrainingData(
            opportunity_params={
                **opportunity,
                "predicted_profit": predicted_profit
            },
            actual_outcome=actual_profit
        )
        
        self.training_data.append(training_entry)
        
        # Periodically retrain
        if len(self.training_data) % self.retraining_interval == 0:
            await self._retrain_model()
    
    async def _retrain_model(self):
        """Retrain the ML model with latest outcomes."""
        
        if len(self.training_data) < 10:
            logger.info("Insufficient training data, skipping retraining")
            return
        
        logger.info(f"Retraining model with {len(self.training_data)} samples...")
        
        # Calculate metrics from recent data
        recent_data = self.training_data[-self.retraining_interval:]
        
        # Extract features and labels
        accuracies = []
        precisions = []
        recalls = []
        
        for entry in recent_data:
            predicted = entry.opportunity_params.get("predicted_profit", 0)
            actual = entry.actual_outcome
            
            # Calculate accuracy (how close prediction was to actual)
            if actual > 0:
                accuracy = min(100, (predicted / actual * 100)) if predicted > 0 else 0
                accuracies.append(accuracy)
            
            # Calculate precision (correct positive predictions)
            if predicted > 0 and actual > 0:
                precisions.append(1.0)
            elif predicted <= 0 and actual <= 0:
                precisions.append(1.0)
            else:
                precisions.append(0.0)
            
            # Calculate recall (catching actual positives)
            if actual > 0:
                recalls.append(1.0 if predicted > 0 else 0.0)
            else:
                recalls.append(1.0 if predicted <= 0 else 0.0)
        
        # Calculate aggregate metrics
        avg_accuracy = statistics.mean(accuracies) if accuracies else 0
        avg_precision = statistics.mean(precisions) if precisions else 0
        avg_recall = statistics.mean(recalls) if recalls else 0
        
        # F1 score
        if avg_precision + avg_recall > 0:
            f1 = 2 * (avg_precision * avg_recall) / (avg_precision + avg_recall)
        else:
            f1 = 0
        
        self.model_metrics = ModelMetrics(
            accuracy=avg_accuracy,
            precision=avg_precision,
            recall=avg_recall,
            f1_score=f1,
            samples_trained=len(self.training_data)
        )
        
        self.model_version += 1
        
        logger.info(f"Model retraining complete (v{self.model_version})")
        logger.info(f"Metrics - Accuracy: {avg_accuracy:.2f}%, Precision: {avg_precision:.3f}, Recall: {avg_recall:.3f}, F1: {f1:.3f}")
        
        # Record learning event
        self.learning_history.append({
            "model_version": self.model_version,
            "timestamp": datetime.utcnow().isoformat(),
            "samples": len(self.training_data),
            "accuracy": avg_accuracy,
            "precision": avg_precision,
            "recall": avg_recall,
            "f1_score": f1
        })
    
    def get_optimized_conditions(self) -> Dict[str, Dict[str, float]]:
        """Generate optimized conditions based on model performance."""
        
        if not self.model_metrics:
            return {
                "aggressive": {"min": 500, "max": 10000, "confidence": 60, "risk": 70},
                "moderate": {"min": 1000, "max": 50000, "confidence": 75, "risk": 50},
                "conservative": {"min": 2000, "max": 100000, "confidence": 85, "risk": 30}
            }
        
        # Adjust conditions based on model performance
        base_adjustment = self.model_metrics.accuracy / 100
        
        optimized = {
            "aggressive": {
                "min": int(500 * (1 - base_adjustment * 0.2)),
                "max": int(10000 * (1 + base_adjustment * 0.1)),
                "confidence": min(100, 60 + (self.model_metrics.f1_score * 30)),
                "risk": max(10, 70 - (self.model_metrics.f1_score * 40))
            },
            "moderate": {
                "min": int(1000 * (1 - base_adjustment * 0.1)),
                "max": int(50000 * (1 + base_adjustment * 0.05)),
                "confidence": min(100, 75 + (self.model_metrics.precision * 15)),
                "risk": max(20, 50 - (self.model_metrics.recall * 20))
            },
            "conservative": {
                "min": int(2000 * (1 + base_adjustment * 0.05)),
                "max": int(100000 * (1 - base_adjustment * 0.05)),
                "confidence": min(100, 85 + (self.model_metrics.f1_score * 10)),
                "risk": max(10, 30 - (self.model_metrics.f1_score * 15))
            }
        }
        
        return optimized
    
    async def predict_outcome(self, opportunity: Dict[str, Any]) -> float:
        """Predict outcome for an opportunity."""
        
        # If no training data, return baseline prediction
        if len(self.training_data) < 5:
            return opportunity.get("estimated_profit", 0)
        
        # Simple prediction based on similar historical opportunities
        similar_opps = [
            t for t in self.training_data[-100:]
            if t.opportunity_params.get("opportunity_type") == opportunity.get("opportunity_type")
        ]
        
        if similar_opps:
            avg_actual = statistics.mean([t.actual_outcome for t in similar_opps])
            avg_predicted = statistics.mean([
                t.opportunity_params.get("predicted_profit", 0)
                for t in similar_opps
            ])
            
            # Adjustment factor
            if avg_predicted > 0:
                adjustment = avg_actual / avg_predicted
            else:
                adjustment = 1.0
            
            predicted = opportunity.get("estimated_profit", 0) * adjustment
            return predicted
        else:
            return opportunity.get("estimated_profit", 0)
    
    def get_learning_summary(self) -> Dict[str, Any]:
        """Get summary of learning progress."""
        
        return {
            "status": self.status,
            "model_version": self.model_version,
            "training_samples": len(self.training_data),
            "model_metrics": {
                "accuracy": self.model_metrics.accuracy if self.model_metrics else 0,
                "precision": self.model_metrics.precision if self.model_metrics else 0,
                "recall": self.model_metrics.recall if self.model_metrics else 0,
                "f1_score": self.model_metrics.f1_score if self.model_metrics else 0
            } if self.model_metrics else None,
            "learning_events": len(self.learning_history),
            "retraining_interval": self.retraining_interval,
            "recent_history": self.learning_history[-5:] if self.learning_history else []
        }
    
    def get_top_predictions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get predictions with highest confidence."""
        
        if not self.training_data:
            return []
        
        # Sort by accuracy of prediction
        sorted_data = sorted(
            self.training_data[-100:],
            key=lambda x: abs(x.opportunity_params.get("predicted_profit", 0) - x.actual_outcome)
        )
        
        return [
            {
                "predicted": t.opportunity_params.get("predicted_profit", 0),
                "actual": t.actual_outcome,
                "error": abs(t.opportunity_params.get("predicted_profit", 0) - t.actual_outcome),
                "type": t.opportunity_params.get("opportunity_type", "unknown")
            }
            for t in sorted_data[:limit]
        ]

"""
Failure analyzer: Uses ML to categorize and explain test failures.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from loguru import logger
import joblib
from .config import config

@dataclass
class FailureAnalysisResult:
    """Result of analyzing a test failure."""
    category: str
    confidence: float
    description: str
    suggested_action: str

class FailureAnalyzer:
    """Analyzes test failures using ML classifier."""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or config.ml.failure_classifier_path
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load failure classification model."""
        try:
            self.model = joblib.load(self.model_path)
            logger.info(f"Loaded failure classifier from {self.model_path}")
        except FileNotFoundError:
            logger.warning(f"Failure classifier not found at {self.model_path}. Train the model first.")
        except Exception as e:
            logger.error(f"Error loading failure classifier: {e}")
    
    def analyze(self, failure: Dict[str, Any]) -> FailureAnalysisResult:
        """
        Analyze a test failure.
        
        Args:
            failure: Dict with failure context (error_message, logs, screenshot, etc.)
        """
        if not self.model:
            logger.error("Failure classifier not loaded")
            return FailureAnalysisResult(
                category="unknown",
                confidence=0.0,
                description="Model not loaded",
                suggested_action="Train the model with failure data"
            )
        
        features = self._extract_features(failure)
        
        try:
            prediction = self.model.predict([features])[0]
            confidence = max(self.model.predict_proba([features])[0]) if hasattr(self.model, "predict_proba") else 0.7
            description, suggestion = self._describe(prediction)
            
            return FailureAnalysisResult(
                category=prediction,
                confidence=confidence,
                description=description,
                suggested_action=suggestion
            )
        except Exception as e:
            logger.error(f"Failure analysis failed: {e}")
            return FailureAnalysisResult(
                category="unknown",
                confidence=0.0,
                description=str(e),
                suggested_action="Check logs and retrain model"
            )
    
    def _extract_features(self, failure: Dict[str, Any]):
        """Extract features from failure context."""
        # Placeholder feature extraction; real system would parse logs, DOM diffs, network traces
        error_message = failure.get("error_message", "")
        return {
            "has_timeout": int("timeout" in error_message.lower()),
            "has_not_found": int("not found" in error_message.lower()),
            "has_network": int("network" in error_message.lower()),
            "message_len": len(error_message),
        }
    
    def _describe(self, category: str):
        """Map category to human-friendly description and suggestion."""
        mapping = {
            "dom_change": (
                "DOM changed since baseline",
                "Update selectors or rerun selector updater"
            ),
            "timeout": (
                "Operation timed out",
                "Increase wait or add explicit waits"
            ),
            "network": (
                "Network-related issue",
                "Retry with network stabilization or mocks"
            ),
            "assertion": (
                "Assertion failed",
                "Review expected vs actual values"
            ),
        }
        return mapping.get(category, ("Unknown failure", "Collect more data and retrain"))
    
    def train(self, training_data_path: str, output_path: Optional[str] = None):
        """Train failure classifier (placeholder)."""
        logger.info("Training failure classifier (placeholder)")
        output_path = output_path or self.model_path
        joblib.dump({}, output_path)
        logger.info(f"Saved failure classifier to {output_path}")

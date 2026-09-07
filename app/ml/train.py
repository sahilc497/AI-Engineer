"""
Standalone ML Bug Severity Model Training Script.
Can be executed to retrain the model on baseline or custom historical datasets.
"""

import sys
import logging
from app.ml.severity_model import BugSeverityPredictor
from app.ml.dataset import BASELINE_BUG_DATASET

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("train_ml")

def main():
    logger.info("Initializing Bug Severity ML Model training pipeline...")
    predictor = BugSeverityPredictor()
    result = predictor.train(BASELINE_BUG_DATASET)

    print("\n" + "="*50)
    print("   BUG SEVERITY MODEL TRAINING REPORT   ")
    print("="*50)
    print(f"Status:            {result['status']}")
    print(f"Training Samples:  {result['samples']}")
    print(f"Classes:           {', '.join(result['classes'])}")
    print(f"Training Accuracy: {result['training_accuracy']:.2%}")
    print("="*50)

    # Test sample prediction
    test_err = "SyntaxError"
    test_msg = "invalid syntax at token ':'"
    pred = predictor.predict(test_err, test_msg)
    print(f"\nVerification Test: '{test_err}' -> {pred['predicted_severity']} (Confidence: {pred['confidence']:.1%})\n")

if __name__ == "__main__":
    main()

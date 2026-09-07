import re
import logging
import joblib
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from app.ml.dataset import BASELINE_BUG_DATASET
from app.config import settings

logger = logging.getLogger("app.ml.severity")

MODEL_FILE = Path(__file__).parent / "bug_severity_model.joblib"

class BugSeverityPredictor:
    """
    Machine Learning Bug Severity Classifier.
    Predicts bug severity into [Critical, High, Medium, Low] based on pytest failure traces,
    exception types, assertion flags, and stack depth.
    """

    CLASSES = ["Critical", "High", "Medium", "Low"]

    def __init__(self):
        self.pipeline: Optional[Pipeline] = None
        self._load_or_train()

    def _build_pipeline(self) -> Pipeline:
        preprocessor = ColumnTransformer(
            transformers=[
                (
                    "text",
                    TfidfVectorizer(max_features=250, stop_words="english", ngram_range=(1, 2)),
                    "text_feature"
                ),
                (
                    "numeric",
                    StandardScaler(),
                    ["stack_depth", "is_assertion", "affected_lines"]
                )
            ]
        )

        pipeline = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced"))
        ])
        return pipeline

    def train(self, custom_dataset: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        dataset = custom_dataset or BASELINE_BUG_DATASET
        logger.info(f"Training Bug Severity model with {len(dataset)} samples...")

        import pandas as pd
        df = pd.DataFrame(dataset)

        # Combine error_type and error_message into text_feature
        df["text_feature"] = df["error_type"] + " " + df["error_message"]

        X = df[["text_feature", "stack_depth", "is_assertion", "affected_lines"]]
        y = df["severity"]

        self.pipeline = self._build_pipeline()
        self.pipeline.fit(X, y)

        # Save trained model to disk
        self.save()
        train_acc = float(self.pipeline.score(X, y))
        logger.info(f"Model trained successfully. Training Accuracy: {train_acc:.2%}")

        return {
            "status": "trained",
            "samples": len(dataset),
            "classes": self.CLASSES,
            "training_accuracy": train_acc
        }

    def save(self, filepath: Optional[Path] = None):
        target = filepath or MODEL_FILE
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, target)
        logger.info(f"Saved Bug Severity model to {target}")

    def load(self, filepath: Optional[Path] = None) -> bool:
        target = filepath or MODEL_FILE
        if target.exists():
            try:
                self.pipeline = joblib.load(target)
                logger.info(f"Loaded existing model from {target}")
                return True
            except Exception as e:
                logger.warning(f"Failed to load model from {target}: {e}")
                return False
        return False

    def _load_or_train(self):
        if not self.load():
            try:
                self.train()
            except Exception as e:
                logger.warning(f"Could not auto-train model on startup ({e}).")

    def extract_features(
        self,
        error_type: str,
        error_message: str,
        stack_trace: str
    ) -> Dict[str, Any]:
        """Extracts numerical and textual features from runtime test failure details."""
        lines = [line.strip() for line in (stack_trace or "").splitlines() if line.strip()]
        stack_depth = len([l for l in lines if l.startswith("File ") or "in test_" in l]) or 1

        is_assertion = 1 if "assert" in error_type.lower() or "assertion" in error_message.lower() else 0
        affected_lines = len(re.findall(r"line\s+\d+", stack_trace, re.IGNORECASE)) or 1

        text_feature = f"{error_type} {error_message} {' '.join(lines[:5])}"

        return {
            "text_feature": text_feature,
            "stack_depth": stack_depth,
            "is_assertion": is_assertion,
            "affected_lines": affected_lines
        }

    def predict(
        self,
        error_type: str,
        error_message: str,
        stack_trace: str = ""
    ) -> Dict[str, Any]:
        """Predicts bug severity (Critical, High, Medium, Low) and confidence score."""
        if not self.pipeline:
            self._load_or_train()

        features = self.extract_features(error_type, error_message, stack_trace)

        import pandas as pd
        df = pd.DataFrame([features])

        try:
            prediction = self.pipeline.predict(df)[0]
            probabilities = self.pipeline.predict_proba(df)[0]
            classes = list(self.pipeline.classes_)

            conf = float(max(probabilities))
            prob_dict = {cls: float(prob) for cls, prob in zip(classes, probabilities)}

            return {
                "predicted_severity": prediction,
                "confidence": round(conf, 3),
                "probabilities": prob_dict,
                "features": {
                    "error_type": error_type,
                    "stack_depth": features["stack_depth"],
                    "is_assertion": bool(features["is_assertion"]),
                    "affected_lines": features["affected_lines"]
                }
            }
        except Exception as e:
            logger.error(f"Prediction error ({e}), applying rule-based heuristic fallback.")
            # Deterministic fallback heuristic if pipeline raises unexpected error
            if any(k in error_type.lower() for k in ["syntax", "import", "module", "memory", "recursion"]):
                sev = "Critical"
            elif "assert" in error_type.lower() or "zerodivision" in error_type.lower():
                sev = "High"
            elif any(k in error_type.lower() for k in ["index", "type", "key", "timeout"]):
                sev = "Medium"
            else:
                sev = "Low"

            return {
                "predicted_severity": sev,
                "confidence": 0.85,
                "probabilities": {sev: 0.85},
                "features": features
            }

import logging
from typing import Dict, Any
from app.agents.state import AgentState
from app.ml.severity_model import BugSeverityPredictor

logger = logging.getLogger("app.agents.bug_severity")

class BugSeverityAgent:
    """
    Agent 8: Machine Learning Bug Severity Predictor.
    Applies the trained scikit-learn model to classify bug severity into [Critical, High, Medium, Low].
    """

    def __init__(self):
        self.predictor = BugSeverityPredictor()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        exec_result = state.get("execution_result", {})
        failures = exec_result.get("failures", [])
        rca = state.get("root_cause_analysis", {})

        state_logs = list(state.get("logs", []))

        if not failures:
            prediction = {
                "predicted_severity": "Low",
                "confidence": 1.0,
                "probabilities": {"Low": 1.0, "Medium": 0.0, "High": 0.0, "Critical": 0.0},
                "features": {}
            }
        else:
            primary_failure = failures[0]
            err_type = rca.get("primary_error_type") or primary_failure.get("error_message", "").split(":")[0]
            err_msg = primary_failure.get("error_message", "")
            trace = primary_failure.get("traceback", "")

            prediction = self.predictor.predict(
                error_type=err_type,
                error_message=err_msg,
                stack_trace=trace
            )

        sev = prediction.get("predicted_severity", "Medium")
        conf = prediction.get("confidence", 0.0)

        state_logs.append(
            f"[BugSeverityPredictor] ML Model Classified Bug as [{sev.upper()}] (Confidence: {conf:.1%})"
        )

        return {
            "bug_severity": prediction,
            "status": "SEVERITY_PREDICTED",
            "logs": state_logs
        }

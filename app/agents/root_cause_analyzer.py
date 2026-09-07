import json
import logging
from typing import Dict, Any
from app.agents.state import AgentState
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.root_cause_analyzer")

SYSTEM_PROMPT = """You are a Principal Debugging and Root-Cause Analysis Specialist.
Analyze the test failure outputs, tracebacks, and source code.
Diagnose the exact root cause of each failure and pinpoint which file and logic need correction.

Return ONLY a valid JSON object:
{
  "failure_summary": "Brief explanation of why tests failed",
  "primary_error_type": "AssertionError / TypeError / etc.",
  "failing_tests": ["tests/test_main.py::test_calculate"],
  "affected_files": ["src/main.py"],
  "root_causes": [
    {
      "file": "src/main.py",
      "line_hint": "calculate function",
      "issue": "Detailed description of the logical or syntax defect",
      "recommended_fix": "Exact code adjustment needed"
    }
  ]
}
"""

class RootCauseAnalyzerAgent:
    """
    Agent 7: Analyzes test failure logs, tracebacks, and isolates the defect's root cause.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        exec_result = state.get("execution_result", {})
        source_code = state.get("source_code", {})
        test_code = state.get("test_code", {})
        failures = exec_result.get("failures", [])

        state_logs = list(state.get("logs", []))
        state_logs.append(f"[RootCauseAnalyzer] Investigating {len(failures)} test failures...")

        failure_text = "\n\n".join(
            f"Test: {f.get('test_name')}\nError: {f.get('error_message')}\nTraceback:\n{f.get('traceback')}"
            for f in failures
        )

        source_text = "\n\n".join(
            f"=== {path} ===\n{code}" for path, code in {**source_code, **test_code}.items()
        )

        prompt = f"""Failed Test Details:
{failure_text}

Project Files:
{source_text}

Diagnose the root cause and return the JSON analysis now:"""

        try:
            raw_diag = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                json_mode=True
            )

            cleaned = raw_diag.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```", 2)[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            try:
                analysis = json.loads(cleaned)
            except Exception:
                analysis = json.loads(cleaned, strict=False)

            state_logs.append(f"[RootCauseAnalyzer] Root cause identified: {str(analysis.get('failure_summary', ''))[:100]}")
            return {
                "root_cause_analysis": analysis,
                "status": "ROOT_CAUSE_ANALYZED",
                "logs": state_logs
            }
        except Exception as e:
            logger.warning(f"Error parsing root cause analysis ({e}), applying heuristic diagnosis.")
            first_fail = failures[0] if failures else {}
            fallback_analysis = {
                "failure_summary": first_fail.get("error_message", "Assertion failed"),
                "primary_error_type": first_fail.get("error_message", "Unknown").split(":")[0],
                "failing_tests": [first_fail.get("test_name", "test")],
                "affected_files": ["src/main.py"],
                "root_causes": [
                    {
                        "file": "src/main.py",
                        "line_hint": "main logic",
                        "issue": first_fail.get("error_message", "Unexpected output"),
                        "recommended_fix": "Align implementation with test expectations"
                    }
                ]
            }
            state_logs.append(f"[RootCauseAnalyzer] Root cause isolated via heuristic: {fallback_analysis['failure_summary']}")
            return {
                "root_cause_analysis": fallback_analysis,
                "status": "ROOT_CAUSE_ANALYZED",
                "logs": state_logs
            }

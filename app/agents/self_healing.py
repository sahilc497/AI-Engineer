import json
import logging
import re
from typing import Dict, Any

from app.agents.code_parser import extract_files_dict
from app.agents.state import AgentState
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.self_healing")

SYSTEM_PROMPT = """You are an Autonomous Software Self-Healing and Repair Specialist.
Your mission is to fix the software defect based on the test failure diagnosis and root cause analysis.

REPAIR GUIDELINES:
1. Examine the root cause diagnosis, failing test output, and current source/test code.
2. Produce complete, working updated code ONLY for the files requiring fixes.
3. Preserve existing working features and adhere to type hints and docstrings.
4. If the failure is a `ModuleNotFoundError` / `ImportError` for an uninstalled third-party package (e.g. `torch`, `tensorflow`, `cv2`, `PIL`, `scipy`), refactor the affected `src/` and `tests/` files to use only the Python standard library (or `numpy`/`pandas`/`scikit-learn`).
5. OUTPUT FORMAT: Output ONLY plain-text file blocks (no JSON wrapping) using this exact format, followed by a one-line explanation:

=== FILE: src/main.py ===
```python
# complete fixed file content
```
=== END FILE ===

=== EXPLANATION ===
Brief explanation of the fix applied.
"""


class SelfHealingAgent:
    """
    Agent 9: Automatically patches and repairs defective code files.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        source_code = dict(state.get("source_code", {}))
        test_code = dict(state.get("test_code", {}))
        rca = state.get("root_cause_analysis", {})
        severity = state.get("bug_severity", {})
        iteration = state.get("repair_iteration", 0) + 1
        history = list(state.get("repair_history", []))

        state_logs = list(state.get("logs", []))
        sev_label = severity.get("predicted_severity", "Medium")
        state_logs.append(
            f"[SelfHealingAgent] (Iteration {iteration}) Initiating automated repair for {sev_label} severity bug..."
        )

        all_files_text = "\n\n".join(
            f"=== {path} ===\n{code}" for path, code in {**source_code, **test_code}.items()
        )

        prompt = f"""Root Cause Analysis:
{json.dumps(rca, indent=2)}

Bug Severity:
{sev_label}

Current Project Files:
{all_files_text}

Output the complete repaired file contents using === FILE: path === blocks now:"""

        try:
            raw_fix = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                max_tokens=8192,
                json_mode=False,
            )

            patched_map = extract_files_dict(raw_fix, allowed_prefixes=("src/", "tests/"))
            if not patched_map:
                raise ValueError("Could not extract repaired file blocks from LLM response")

            expl_match = re.search(r"===\s*EXPLANATION\s*===\s*(.*)", raw_fix, re.DOTALL | re.IGNORECASE)
            if expl_match:
                explanation = expl_match.group(1).strip().splitlines()[0][:200]
            else:
                explanation = "Applied automated patch for failing tests"

            applied_files = []
            for file_path, content in patched_map.items():
                if file_path in source_code or file_path.startswith("src/"):
                    source_code[file_path] = content
                    applied_files.append(file_path)
                elif file_path in test_code or file_path.startswith("tests/"):
                    test_code[file_path] = content
                    applied_files.append(file_path)

            repair_record = {
                "iteration": iteration,
                "severity": sev_label,
                "explanation": explanation,
                "patched_files": applied_files,
            }
            history.append(repair_record)

            state_logs.append(
                f"[SelfHealingAgent] Successfully patched {len(applied_files)} files: {', '.join(applied_files)}. "
                f"Fix: {explanation[:80]}"
            )

            return {
                "source_code": source_code,
                "test_code": test_code,
                "repair_iteration": iteration,
                "repair_history": history,
                "status": "REPAIRED",
                "logs": state_logs,
            }
        except Exception as e:
            logger.warning(f"Error executing automated repair: {e}")
            history.append({
                "iteration": iteration,
                "severity": sev_label,
                "explanation": f"Repair attempt failed: {str(e)[:120]}",
                "patched_files": [],
            })
            state_logs.append(f"[SelfHealingAgent] Repair iteration {iteration} failed: {e}")
            return {
                "repair_iteration": iteration,
                "repair_history": history,
                "status": "REPAIRED",
                "logs": state_logs,
            }

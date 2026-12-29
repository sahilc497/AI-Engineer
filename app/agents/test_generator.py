import json
import logging
from typing import Dict, Any

from app.agents.code_parser import extract_files_dict, is_valid_python_map
from app.agents.state import AgentState
from app.config import settings
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.test_generator")

SYSTEM_PROMPT = """You are a Senior Software Quality Engineer specializing in Pytest test suites.
Generate a comprehensive, accurate pytest test suite for the EXACT provided Python source code.

TESTING GUIDELINES:
1. Every test function MUST start with `test_`.
2. Only import classes, functions, and attributes that ACTUALLY EXIST in the provided `src/` files.
3. Cover:
   - Happy path functionality matching the exact signatures and return types of the source code
   - Edge cases (zero values, negative numbers, empty strings/lists, None values, boundary values)
   - Input validation and exception testing with `pytest.raises(...)`
4. DEPENDENCY RULE: Only import `pytest`, Python standard library modules, and packages already used by the provided `src/` code. Do NOT introduce uninstalled packages like `torch`, `tensorflow`, `keras`, `cv2`, or `PIL`.
5. OUTPUT FORMAT: Output ONLY plain-text file blocks using this EXACT format (no JSON wrapping, no extra prose):

=== FILE: tests/test_main.py ===
```python
import pytest
from src.main import ...
```
=== END FILE ===
"""


class TestGeneratorAgent:
    """
    Agent 5: Generates comprehensive Pytest test suites covering unit and functional scenarios.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        source_code = state.get("source_code", {})
        spec = state.get("spec", {})
        req = state["requirement"]

        state_logs = list(state.get("logs", []))
        state_logs.append("[TestGenerator] Synthesizing comprehensive Pytest suite...")

        code_bundle = "\n\n".join(
            f"=== File: {path} ===\n{code}" for path, code in source_code.items()
        )

        prompt = f"""Requirement:
{req}

Specification:
{json.dumps(spec, indent=2)}

Source Code:
{code_bundle}

Generate complete pytest test files inside the 'tests/' directory using === FILE: tests/... === blocks now:"""

        try:
            raw_tests = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                max_tokens=8192,
                json_mode=False,
            )

            test_files = extract_files_dict(raw_tests, allowed_prefixes=("tests/",))
            syntax_ok, syntax_err = is_valid_python_map(test_files) if test_files else (False, "no test files extracted")

            if not test_files or not syntax_ok:
                logger.warning(f"First test generation attempt invalid ({syntax_err}). Retrying...")
                state_logs.append(f"[TestGenerator] First attempt invalid ({syntax_err}); retrying cleanly...")
                retry_prompt = (
                    f"{prompt}\n\n"
                    f"PREVIOUS ATTEMPT ISSUE: {syntax_err}\n"
                    "Wrap every test file strictly inside === FILE: tests/<name>.py === ... === END FILE === blocks "
                    "and ensure valid Python syntax."
                )
                raw_tests = await self.llm.generate(
                    prompt=retry_prompt,
                    system_prompt=SYSTEM_PROMPT,
                    max_tokens=8192,
                    json_mode=False,
                )
                test_files = extract_files_dict(raw_tests, allowed_prefixes=("tests/",))
                if not test_files:
                    raise ValueError("Could not extract pytest files from LLM response after retry")

            if "tests/__init__.py" not in test_files:
                test_files["tests/__init__.py"] = "# Test Suite\n"

            test_names = list(test_files.keys())
            state_logs.append(f"[TestGenerator] Generated {len(test_names)} test files: {', '.join(test_names)}")

            return {
                "test_code": test_files,
                "status": "TESTS_GENERATED",
                "logs": state_logs,
            }
        except Exception as e:
            logger.error(f"Test generation failed ({e}).")
            state_logs.append(f"[TestGenerator] ERROR: LLM test generation failed: {e}")

            if settings.LLM_PROVIDER.lower().strip() == "mock":
                default_tests = {
                    "tests/__init__.py": "# Test Suite\n",
                    "tests/test_main.py": """import pytest


def test_module_import():
    import src.main
    assert src.main is not None


def test_service_basic_execution():
    from src.main import AppService
    service = AppService()
    res = service.process({"name": "test_record", "value": 100})
    assert res["processed"] is True
    assert service.count() == 1


def test_service_invalid_input():
    from src.main import AppService
    service = AppService()
    with pytest.raises((ValueError, TypeError)):
        service.process(None)
""",
                }
                return {
                    "test_code": default_tests,
                    "status": "TESTS_GENERATED",
                    "logs": state_logs,
                }

            raise RuntimeError(f"TestGeneratorAgent failed to generate valid tests: {e}") from e

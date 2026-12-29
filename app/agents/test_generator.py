import json
import logging
from typing import Dict, Any
from app.agents.state import AgentState
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.test_generator")

SYSTEM_PROMPT = """You are a Senior Software Quality Engineer specializing in Pytest test suites.
Generate a comprehensive, robust pytest test suite for the provided Python source code.

TESTING GUIDELINES:
1. Every test function MUST start with `test_`.
2. Cover:
   - Happy path functionality
   - Edge cases (zero values, negative numbers, empty strings/lists, None values)
   - Input validation and exception testing with `pytest.raises(...)`
3. Always import modules correctly from `src` (e.g. `from src.main import ...`).
4. DEPENDENCY RULE: Only import `pytest`, Python standard library modules, and packages already used by the provided `src/` code. Do NOT introduce uninstalled packages like `torch`, `tensorflow`, `keras`, `cv2`, or `PIL` in tests.
5. Output ONLY a valid JSON object mapping test file path to code content:
{
  "tests/__init__.py": "# test suite\\n",
  "tests/test_main.py": "import pytest\\nfrom src.main import ...\\n"
}
Do not return Markdown or explanatory text.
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

Generate all required pytest test files inside the 'tests/' directory now:"""

        try:
            raw_tests = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                json_mode=True
            )

            cleaned = raw_tests.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```", 2)[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            test_files = None
            try:
                test_files = json.loads(cleaned)
            except Exception:
                try:
                    test_files = json.loads(cleaned, strict=False)
                except Exception:
                    import re
                    matches = re.findall(r'"(tests/[^"]+)"\s*:\s*"((?:[^"\\]|\\.)*)"', cleaned, re.DOTALL)
                    if matches:
                        test_files = {
                            m[0]: m[1].encode().decode('unicode_escape', errors='replace')
                            for m in matches
                        }

            if not test_files or not isinstance(test_files, dict):
                raise ValueError("Could not extract test dictionary from LLM response")

            if "tests/__init__.py" not in test_files:
                test_files["tests/__init__.py"] = "# Test Suite\n"

            test_names = list(test_files.keys())
            state_logs.append(f"[TestGenerator] Generated {len(test_names)} test files: {', '.join(test_names)}")

            return {
                "test_code": test_files,
                "status": "TESTS_GENERATED",
                "logs": state_logs
            }
        except Exception as e:
            logger.warning(f"Error parsing test suite JSON ({e}), creating default pytest suite.")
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
"""
            }
            state_logs.append(f"[TestGenerator] Built baseline test suite with 3 test cases.")
            return {
                "test_code": default_tests,
                "status": "TESTS_GENERATED",
                "logs": state_logs
            }

import json
import logging
from typing import Dict, Any

from app.agents.code_parser import extract_files_dict, is_valid_python_map
from app.agents.state import AgentState
from app.config import settings
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.code_generator")

SYSTEM_PROMPT = """You are an elite Staff Software Engineer.
Generate production-ready, modular, and clean Python 3.10+ source code that genuinely implements the user's requirement and architecture specification.

CRITICAL CODE REQUIREMENTS:
1. Write REAL, domain-specific, working Python code (never generic placeholder/stub classes).
2. Include complete type annotations, docstrings, and input validation.
3. Handle edge cases (empty collections, division by zero, invalid types, null checks, boundary values).
4. Organize into 2-4 clean, concise modular files inside the 'src/' directory (e.g., 'src/__init__.py', 'src/models.py', 'src/service.py', 'src/main.py').
5. Ensure files cleanly import from one another using package imports (e.g. `from src.models import ...`).
6. DEPENDENCY RULE: Only use the Python 3.10+ standard library (and optionally `numpy`, `pandas`, or `scikit-learn` if truly required). Do NOT import uninstalled third-party packages such as `torch`, `tensorflow`, `keras`, `cv2`, `PIL`, `scipy`, or `skimage`. If a requirement mentions deep learning, computer vision, or medical imaging, implement a clean, self-contained pure-Python / `numpy` / `scikit-learn` feature-based pipeline that works out of the box in the sandbox.
7. OUTPUT FORMAT: Output ONLY plain-text file blocks using this EXACT format (no JSON wrapping, no extra prose):

=== FILE: src/models.py ===
```python
# complete python code here
```
=== END FILE ===

=== FILE: src/main.py ===
```python
# complete python code here
```
=== END FILE ===
"""


class CodeGeneratorAgent:
    """
    Agent 3: Generates modular, production-ready Python source code.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    @staticmethod
    def _extract_files_dict(raw_code: str) -> Dict[str, str] | None:
        return extract_files_dict(raw_code, allowed_prefixes=("src/",))

    async def run(self, state: AgentState) -> Dict[str, Any]:
        req = state["requirement"]
        spec = state.get("spec", {})
        rag_context = state.get("rag_context", [])

        state_logs = list(state.get("logs", []))
        state_logs.append("[CodeGenerator] Synthesizing modular Python source code...")

        rag_summary = ""
        if rag_context:
            rag_summary = "Domain Guidelines & Context from Knowledge Base:\n" + "\n".join(
                f"- {c.get('content', '')[:300]}" for c in rag_context[:3]
            )

        prompt = f"""Requirement:
{req}

Specification:
{json.dumps(spec, indent=2)}

{rag_summary}

Generate 2-4 complete, working Python source files in the 'src/' directory using === FILE: src/... === blocks now:"""

        try:
            raw_code = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                max_tokens=8192,
                json_mode=False,
            )

            files_dict = self._extract_files_dict(raw_code)
            syntax_ok, syntax_err = is_valid_python_map(files_dict) if files_dict else (False, "no files extracted")

            # Retry once if output could not be parsed or contained a syntax error
            if not files_dict or not syntax_ok:
                logger.warning(f"First code generation attempt invalid ({syntax_err}). Retrying...")
                state_logs.append(f"[CodeGenerator] First attempt invalid ({syntax_err}); retrying cleanly...")
                retry_prompt = (
                    f"{prompt}\n\n"
                    f"PREVIOUS ATTEMPT ISSUE: {syntax_err}\n"
                    "Keep every file concise, syntactically valid Python 3.10+, and wrap each file strictly inside "
                    "=== FILE: src/<name>.py === ... === END FILE === blocks."
                )
                raw_code = await self.llm.generate(
                    prompt=retry_prompt,
                    system_prompt=SYSTEM_PROMPT,
                    max_tokens=8192,
                    json_mode=False,
                )
                files_dict = self._extract_files_dict(raw_code)
                if not files_dict:
                    raise ValueError("Could not extract Python source files from LLM response after retry")

            # Ensure src/__init__.py exists
            if "src/__init__.py" not in files_dict:
                files_dict["src/__init__.py"] = "# Autonomous Generated Package\n"

            file_names = list(files_dict.keys())
            state_logs.append(f"[CodeGenerator] Generated {len(file_names)} source files: {', '.join(file_names)}")

            return {
                "source_code": files_dict,
                "status": "CODE_GENERATED",
                "logs": state_logs,
            }
        except Exception as e:
            logger.error(f"Code generation failed ({e}).")
            state_logs.append(f"[CodeGenerator] ERROR: LLM code generation failed: {e}")

            # Only provide a deterministic stub in explicit offline mock mode
            if settings.LLM_PROVIDER.lower().strip() == "mock":
                proj_name = spec.get("project_name", "app")
                default_files = {
                    "src/__init__.py": "# Autonomous Generated Package\n",
                    "src/main.py": f'''"""
Module: {proj_name}
Offline Mock Implementation
"""
from typing import List, Dict, Any


class AppService:
    """Offline mock service implementation for {req[:50]}."""

    def __init__(self):
        self.records: List[Dict[str, Any]] = []

    def process(self, item: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(item, dict):
            raise TypeError("Item must be a dictionary")
        if not item:
            raise ValueError("Item cannot be empty")
        result = dict(item)
        result["processed"] = True
        self.records.append(result)
        return result

    def get_all(self) -> List[Dict[str, Any]]:
        return list(self.records)

    def count(self) -> int:
        return len(self.records)
''',
                }
                return {
                    "source_code": default_files,
                    "status": "CODE_GENERATED",
                    "logs": state_logs,
                }

            raise RuntimeError(f"CodeGeneratorAgent failed to generate valid source code: {e}") from e

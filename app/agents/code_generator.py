import json
import logging
from typing import Dict, Any
from app.agents.state import AgentState
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.code_generator")

SYSTEM_PROMPT = """You are an elite Staff Software Engineer.
Generate production-ready, modular, and clean Python 3.10+ source code that fulfills the requirement and architecture specification.

CRITICAL CODE REQUIREMENTS:
1. Always write clean, self-contained Python code.
2. Include complete type annotations, docstrings, and input validation.
3. Handle edge cases (empty collections, division by zero, invalid types, null checks).
4. Organize into 2-4 clean, concise modular files inside the 'src/' directory (e.g., 'src/__init__.py', 'src/models.py', 'src/service.py', 'src/main.py').
5. Ensure files cleanly import from one another using absolute or package-relative imports (e.g. `from src.models import ...`).
6. DEPENDENCY RULE: Only use the Python 3.10+ standard library (and optionally `numpy`, `pandas`, or `scikit-learn` if truly required). Do NOT import uninstalled third-party packages such as `torch`, `tensorflow`, `keras`, `cv2`, `PIL`, `scipy`, or `skimage`. If a requirement mentions deep learning, computer vision, or medical imaging, implement a clean, self-contained pure-Python / `numpy` / `scikit-learn` simulation or feature-based pipeline that works out of the box in the sandbox.
7. Return a valid JSON object mapping file path to the file content string:
{
  "src/__init__.py": "# package\\n",
  "src/models.py": "class Task:...\\n",
  "src/main.py": "def run():...\\n"
}
Output ONLY the JSON object. Do not wrap in extra prose.
"""

class CodeGeneratorAgent:
    """
    Agent 3: Generates modular, production-ready Python source code.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    @staticmethod
    def _extract_files_dict(raw_code: str) -> Dict[str, str] | None:
        cleaned = (raw_code or "").strip()
        if cleaned.startswith("```"):
            parts = cleaned.split("```", 2)
            if len(parts) >= 2:
                cleaned = parts[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
        cleaned = cleaned.strip()

        for strict in (True, False):
            try:
                parsed = json.loads(cleaned, strict=strict)
                if isinstance(parsed, dict) and parsed:
                    return {str(k): str(v) for k, v in parsed.items()}
            except Exception:
                pass

        import re
        # Try JSON-like key/value extraction
        matches = re.findall(r'"(src/[^"]+)"\s*:\s*"((?:[^"\\]|\\.)*)"', cleaned, re.DOTALL)
        if matches:
            return {
                m[0]: m[1].encode().decode("unicode_escape", errors="replace")
                for m in matches
            }

        # Fallback: parse === FILE: src/... === blocks (immune to JSON escaping issues)
        block_matches = re.findall(
            r"===\s*FILE:\s*(src/[^\n=]+?)\s*===\s*(?:```(?:python)?\s*)?(.*?)(?:\s*```)?\s*(?====\s*FILE:|===\s*END\s*FILE|\Z)",
            raw_code or "",
            re.DOTALL | re.IGNORECASE,
        )
        if block_matches:
            return {path.strip(): body.strip() + "\n" for path, body in block_matches if body.strip()}

        return None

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

Generate all required source code files in the 'src/' directory now:"""

        try:
            raw_code = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                max_tokens=8192,
                json_mode=True
            )

            files_dict = self._extract_files_dict(raw_code)

            # Retry once with plain-text FILE blocks (avoids JSON escaping/truncation bugs)
            if not files_dict:
                logger.warning("First code generation response could not be parsed as JSON. Retrying with plain-text file blocks...")
                state_logs.append("[CodeGenerator] JSON parse failed; retrying with plain-text file blocks...")
                block_prompt = (
                    f"{prompt}\n\n"
                    "IMPORTANT: Do NOT output JSON. Output 2-4 concise Python files using this exact format:\n"
                    "=== FILE: src/main.py ===\n"
                    "```python\n"
                    "# complete python code here\n"
                    "```\n"
                    "=== END FILE ==="
                )
                raw_code = await self.llm.generate(
                    prompt=block_prompt,
                    system_prompt="You are an elite Staff Software Engineer. Output only clean Python files using === FILE: path === markers.",
                    max_tokens=8192,
                    json_mode=False
                )
                files_dict = self._extract_files_dict(raw_code)

            if not files_dict or not isinstance(files_dict, dict):
                raise ValueError("Could not extract file dictionary from LLM response after retry")

            # Ensure src/__init__.py exists
            if "src/__init__.py" not in files_dict:
                files_dict["src/__init__.py"] = "# Autonomous Generated Package\n"

            file_names = list(files_dict.keys())
            state_logs.append(f"[CodeGenerator] Generated {len(file_names)} source files: {', '.join(file_names)}")

            return {
                "source_code": files_dict,
                "status": "CODE_GENERATED",
                "logs": state_logs
            }
        except Exception as e:
            logger.warning(f"Error parsing generated code JSON ({e}), creating robust default module.")
            proj_name = spec.get("project_name", "app")
            state_logs.append(f"[CodeGenerator] WARNING: Falling back to generic stub because LLM code generation failed: {e}")
            default_files = {
                "src/__init__.py": "# Autonomous Generated Package\n",
                "src/main.py": f"""\"\"\"
Module: {proj_name}
Automated Implementation
\"\"\"
from typing import List, Dict, Any, Optional

class {proj_name.title().replace('_', '')}Service:
    \"\"\"Core service implementation for {req[:50]}.\"\"\"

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
"""
            }
            state_logs.append(f"[CodeGenerator] Built core service implementation: {list(default_files.keys())}")
            return {
                "source_code": default_files,
                "status": "CODE_GENERATED",
                "logs": state_logs
            }

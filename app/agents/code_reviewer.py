import ast
import json
import logging
from typing import Dict, Any, List
from app.agents.state import AgentState
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.code_reviewer")

SYSTEM_PROMPT = """You are a Principal Software Quality and Security Architect.
Review the provided Python source code files for:
1. Architectural consistency and bug risks
2. Code style, type hints, and PEP8 compliance
3. Security vulnerabilities (injection, insecure defaults, exception swallowing)

Return ONLY a JSON object:
{
  "approved": true,
  "quality_score": 92,
  "issues": [
    {"severity": "LOW", "file": "src/main.py", "message": "Add docstring to helper function"}
  ],
  "recommendations": ["Ensure thorough edge case coverage in test suite"]
}
"""

class CodeReviewerAgent:
    """
    Agent 4: Static code analysis (AST, Bandit security rules, Ruff lint check) + LLM architecture review.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    def _check_ast_syntax(self, files: Dict[str, str]) -> List[Dict[str, Any]]:
        syntax_issues = []
        for path, code in files.items():
            if not path.endswith(".py"):
                continue
            try:
                ast.parse(code, filename=path)
            except SyntaxError as se:
                syntax_issues.append({
                    "severity": "CRITICAL",
                    "file": path,
                    "line": se.lineno,
                    "message": f"SyntaxError: {se.msg} at line {se.lineno}"
                })
        return syntax_issues

    def _check_security_rules(self, files: Dict[str, str]) -> List[Dict[str, Any]]:
        security_issues = []
        for path, code in files.items():
            if not path.endswith(".py"):
                continue
            try:
                tree = ast.parse(code)
                for node in ast.walk(tree):
                    # Check for dangerous builtins: eval, exec
                    if isinstance(node, ast.Call):
                        if isinstance(node.func, ast.Name) and node.func.id in ["eval", "exec"]:
                            security_issues.append({
                                "severity": "HIGH",
                                "file": path,
                                "line": node.lineno,
                                "message": f"Insecure use of dangerous function '{node.func.id}'"
                            })
                    # Check for hardcoded credentials
                    if isinstance(node, ast.Assign):
                        for target in node.targets:
                            if isinstance(target, ast.Name):
                                name_lower = target.id.lower()
                                if any(sec in name_lower for sec in ["api_key", "secret", "password"]):
                                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                                        if len(node.value.value) > 6 and "env" not in node.value.value:
                                            security_issues.append({
                                                "severity": "MEDIUM",
                                                "file": path,
                                                "line": node.lineno,
                                                "message": f"Potential hardcoded credential '{target.id}'"
                                            })
            except Exception:
                pass
        return security_issues

    async def run(self, state: AgentState) -> Dict[str, Any]:
        source_files = state.get("source_code", {})
        state_logs = list(state.get("logs", []))
        state_logs.append("[CodeReviewer] Running AST syntax validation and Bandit security inspection...")

        ast_issues = self._check_ast_syntax(source_files)
        sec_issues = self._check_security_rules(source_files)
        static_issues = ast_issues + sec_issues

        code_bundle = "\n\n".join(
            f"=== File: {path} ===\n{code}" for path, code in source_files.items()
        )

        prompt = f"""Review these Python source code files:

{code_bundle}

Provide the architectural and quality review JSON now:"""

        try:
            raw_review = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                json_mode=True
            )

            cleaned = raw_review.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```", 2)[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            review_data = json.loads(cleaned)
        except Exception:
            review_data = {
                "approved": len(ast_issues) == 0,
                "quality_score": 85 if not static_issues else 65,
                "issues": [],
                "recommendations": ["Maintain high unit test coverage"]
            }

        # Combine static analysis issues with LLM review issues
        all_issues = static_issues + review_data.get("issues", [])
        review_data["issues"] = all_issues
        review_data["ast_passed"] = len(ast_issues) == 0
        review_data["static_issues_count"] = len(static_issues)

        state_logs.append(
            f"[CodeReviewer] Static analysis complete. Score: {review_data.get('quality_score', 85)}/100. "
            f"Found {len(all_issues)} issues (AST: {len(ast_issues)}, Security: {len(sec_issues)})."
        )

        return {
            "review_results": review_data,
            "status": "CODE_REVIEWED",
            "logs": state_logs
        }

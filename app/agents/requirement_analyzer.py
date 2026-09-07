import json
import logging
from typing import Dict, Any
from app.agents.state import AgentState
from app.llm.factory import get_llm_provider

logger = logging.getLogger("app.agents.requirement_analyzer")

SYSTEM_PROMPT = """You are a Principal Software Architect.
Analyze the user's software requirement and create an unambiguous, rigorous technical specification.
Return ONLY a valid JSON object matching this schema:
{
  "project_name": "short_snake_case_name",
  "title": "Human Readable Project Title",
  "summary": "Brief 2-sentence technical summary",
  "core_features": ["feature 1", "feature 2"],
  "architecture_pattern": "Modular Service Layer / Functional",
  "file_structure": ["src/main.py", "src/models.py", "src/utils.py"],
  "functions_and_classes": [
    {
      "name": "function_or_class_name",
      "file": "src/main.py",
      "purpose": "description",
      "signature": "def example(arg: type) -> return_type"
    }
  ],
  "edge_cases": ["zero division", "empty lists", "invalid types"],
  "required_packages": ["pytest"]
}
"""

class RequirementAnalyzerAgent:
    """
    Agent 1: Analyzes software requirements and produces a formal architectural specification.
    """

    def __init__(self):
        self.llm = get_llm_provider()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        req = state["requirement"]
        logger.info(f"Analyzing requirement: {req[:80]}...")
        state_logs = list(state.get("logs", []))
        state_logs.append(f"[RequirementAnalyzer] Decomposing requirement: '{req[:60]}...'")

        prompt = f"""Analyze this software requirement and output the formal technical specification:

Requirement:
\"\"\"{req}\"\"\"

Provide the complete JSON specification now:"""

        try:
            raw_response = await self.llm.generate(
                prompt=prompt,
                system_prompt=SYSTEM_PROMPT,
                json_mode=True
            )

            # Strip markdown code fencing if LLM includes it
            cleaned = raw_response.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```", 2)[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            spec = json.loads(cleaned)
            state_logs.append(f"[RequirementAnalyzer] Generated architecture specification for '{spec.get('project_name', 'project')}'.")
            return {
                "spec": spec,
                "status": "REQUIREMENT_ANALYZED",
                "logs": state_logs
            }
        except Exception as e:
            logger.warning(f"Error parsing requirement spec JSON ({e}), using default structured specification.")
            fallback_spec = {
                "project_name": "ai_generated_app",
                "title": "AI Generated Application",
                "summary": req[:150],
                "core_features": ["Core Data Processing", "Validation", "Error Handling"],
                "architecture_pattern": "Modular Service Layer",
                "file_structure": ["src/main.py", "src/models.py"],
                "functions_and_classes": [],
                "edge_cases": ["Invalid input types", "Empty values", "Boundary conditions"],
                "required_packages": ["pytest"]
            }
            state_logs.append(f"[RequirementAnalyzer] Specification parsed with fallback baseline.")
            return {
                "spec": fallback_spec,
                "status": "REQUIREMENT_ANALYZED",
                "logs": state_logs
            }

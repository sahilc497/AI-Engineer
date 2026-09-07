import json
import logging
from typing import List, Optional
from app.llm.base import BaseLLMProvider

logger = logging.getLogger("app.llm.mock")

class MockLLMProvider(BaseLLMProvider):
    """
    Mock LLM provider for offline testing and deterministic demonstrations.
    """

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False
    ) -> str:
        prompt_lower = prompt.lower()
        if "analyze" in prompt_lower or "specification" in prompt_lower:
            spec = {
                "project_name": "task_ledger",
                "summary": "Automated Software System with robust architecture",
                "features": ["Core Data Processing", "Validation", "Logging"],
                "tech_stack": ["Python 3.11", "Pytest"],
                "file_structure": ["src/main.py", "src/models.py", "tests/test_main.py"]
            }
            return json.dumps(spec) if json_mode else f"Specification:\n{json.dumps(spec, indent=2)}"

        if "review" in prompt_lower:
            return json.dumps({
                "status": "APPROVED",
                "issues": [],
                "quality_score": 95
            }) if json_mode else "Review passed. Code quality score: 95/100."

        if "test" in prompt_lower or "pytest" in prompt_lower:
            return """
import pytest
from src.main import calculate_total

def test_calculate_total_basic():
    assert calculate_total([10.0, 20.0]) == 30.0

def test_calculate_total_empty():
    assert calculate_total([]) == 0.0
"""

        # Default code generator response
        return """
# src/main.py
def calculate_total(amounts: list[float]) -> float:
    \"\"\"Calculate total sum of amounts.\"\"\"
    return sum(amounts)
"""

    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        import hashlib
        embeddings = []
        for text in texts:
            h = hashlib.sha256(text.encode()).digest()
            pseudo = [(float(b) / 255.0 - 0.5) for b in (h * 32)[:1024]]
            embeddings.append(pseudo)
        return embeddings

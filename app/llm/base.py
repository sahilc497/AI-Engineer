from abc import ABC, abstractmethod
from typing import List, Optional

class BaseLLMProvider(ABC):
    """
    Standard interface for all LLM providers (Mistral, Mock, Groq, etc.)
    Ensures easy swapping and testability.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are an expert AI software engineer.",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False
    ) -> str:
        """Generate a text or JSON completion."""
        pass

    @abstractmethod
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate vector embeddings for RAG."""
        pass

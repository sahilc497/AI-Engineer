import logging
from app.config import settings
from app.llm.base import BaseLLMProvider
from app.llm.gemini_provider import GeminiProvider
from app.llm.mistral_provider import MistralProvider
from app.llm.mock_provider import MockLLMProvider

logger = logging.getLogger("app.llm.factory")

_cached_provider: BaseLLMProvider = None

def get_llm_provider(force_provider: str = None) -> BaseLLMProvider:
    """
    Returns an instance of BaseLLMProvider based on configuration or override.
    """
    global _cached_provider
    provider_name = (force_provider or settings.LLM_PROVIDER).lower().strip()

    if provider_name == "mistral":
        if not settings.MISTRAL_API_KEY:
            logger.warning("MISTRAL_API_KEY is empty. Falling back to Mock provider.")
            return MockLLMProvider()
        return MistralProvider()
    elif provider_name == "gemini":
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY is empty. Falling back to Mock provider.")
            return MockLLMProvider()
        return GeminiProvider()
    elif provider_name == "mock":
        return MockLLMProvider()
    else:
        logger.info(f"Provider '{provider_name}' specified. Defaulting to Mistral provider.")
        return MistralProvider()

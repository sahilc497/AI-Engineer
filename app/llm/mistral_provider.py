import logging
import asyncio
from typing import List, Optional
try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral
from app.llm.base import BaseLLMProvider
from app.config import settings

logger = logging.getLogger("app.llm.mistral")

class MistralProvider(BaseLLMProvider):
    """
    Official Mistral API integration for Chat Completions and Embeddings.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        self.api_key = api_key or settings.MISTRAL_API_KEY
        self.model_name = model_name or settings.MODEL_NAME or "ministral-8b-latest"
        self.base_url = base_url or settings.MISTRAL_BASE_URL

        if not self.api_key:
            logger.warning("Mistral API key not configured! Please set MISTRAL_API_KEY in .env.")

        self.client = Mistral(api_key=self.api_key)

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a senior full-stack AI software engineer.",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False
    ) -> str:
        temp = temperature if temperature is not None else settings.LLM_TEMPERATURE
        max_t = max_tokens if max_tokens is not None else settings.LLM_MAX_TOKENS

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]

        response_format = {"type": "json_object"} if json_mode else None

        try:
            # Using complete_async in modern mistralai SDK
            if hasattr(self.client.chat, "complete_async"):
                response = await self.client.chat.complete_async(
                    model=self.model_name,
                    messages=messages,
                    temperature=temp,
                    max_tokens=max_t,
                    response_format=response_format
                )
            else:
                # Synchronous fallback executed in thread pool
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.client.chat.complete(
                        model=self.model_name,
                        messages=messages,
                        temperature=temp,
                        max_tokens=max_t,
                        response_format=response_format
                    )
                )

            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error calling Mistral API ({self.model_name}): {e}")
            raise

    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        emb_model = settings.EMBEDDING_MODEL if settings.EMBEDDING_MODEL and "mistral" in settings.EMBEDDING_MODEL.lower() else "mistral-embed"
        try:
            if hasattr(self.client.embeddings, "create_async"):
                response = await self.client.embeddings.create_async(
                    model=emb_model,
                    inputs=texts
                )
            else:
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.client.embeddings.create(
                        model=emb_model,
                        inputs=texts
                    )
                )

            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error(f"Error generating Mistral embeddings: {e}")
            # Fallback deterministic pseudo-embedding (1024-dim) if offline or API limit
            import hashlib
            embeddings = []
            for text in texts:
                h = hashlib.sha256(text.encode()).digest()
                pseudo = [(float(b) / 255.0 - 0.5) for b in (h * 32)[:1024]]
                embeddings.append(pseudo)
            return embeddings

import asyncio
import hashlib
import logging
from typing import List, Optional

import httpx

from app.config import settings
from app.llm.base import BaseLLMProvider

logger = logging.getLogger("app.llm.gemini")

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_GEMINI_EMBEDDING_MODEL = "text-embedding-004"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class GeminiProvider(BaseLLMProvider):
    """
    Google Gemini REST API integration via httpx (no extra SDK dependency).
    Supports chat completions (with optional JSON mode) and embeddings.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        self.api_key = api_key or settings.GEMINI_API_KEY
        configured_model = (model_name or settings.MODEL_NAME or "").strip()
        if not configured_model or "mistral" in configured_model.lower() or "ministral" in configured_model.lower():
            self.model_name = DEFAULT_GEMINI_MODEL
        else:
            self.model_name = configured_model

        if not self.api_key:
            logger.warning("Gemini API key not configured! Please set GEMINI_API_KEY in .env.")

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a senior full-stack AI software engineer.",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
    ) -> str:
        temp = temperature if temperature is not None else settings.LLM_TEMPERATURE
        max_t = max_tokens if max_tokens is not None else settings.LLM_MAX_TOKENS
        url = f"{GEMINI_API_BASE}/models/{self.model_name}:generateContent"

        generation_config = {
            "temperature": temp,
            "maxOutputTokens": max_t,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        max_attempts = 4
        last_error: Optional[Exception] = None

        for attempt in range(1, max_attempts + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                    response = await client.post(
                        url,
                        headers={"x-goog-api-key": self.api_key},
                        json=payload,
                    )
                    if response.status_code in RETRYABLE_STATUS_CODES and attempt < max_attempts:
                        wait_s = 2 ** attempt
                        logger.warning(
                            f"Gemini API HTTP {response.status_code} (attempt {attempt}/{max_attempts}); "
                            f"retrying in {wait_s}s..."
                        )
                        await asyncio.sleep(wait_s)
                        continue
                    if response.status_code >= 400:
                        raise RuntimeError(
                            f"Gemini API HTTP {response.status_code}: {response.text[:400]}"
                        )
                    data = response.json()

                candidates = data.get("candidates") or []
                if not candidates:
                    raise ValueError(f"Gemini returned no candidates: {data}")
                parts = (candidates[0].get("content") or {}).get("parts") or []
                text = "".join(part.get("text", "") for part in parts)
                if not text:
                    raise ValueError(f"Gemini returned empty text: {data}")
                return text
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last_error = e
                if attempt < max_attempts:
                    wait_s = 2 ** attempt
                    logger.warning(
                        f"Gemini network error (attempt {attempt}/{max_attempts}): {e}; retrying in {wait_s}s..."
                    )
                    await asyncio.sleep(wait_s)
                    continue
                logger.error(f"Error calling Gemini API ({self.model_name}): {e}")
                raise
            except Exception as e:
                last_error = e
                logger.error(f"Error calling Gemini API ({self.model_name}): {e}")
                raise

        raise RuntimeError(f"Gemini API failed after {max_attempts} attempts: {last_error}")

    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        url = f"{GEMINI_API_BASE}/models/{DEFAULT_GEMINI_EMBEDDING_MODEL}:batchEmbedContents"
        payload = {
            "requests": [
                {
                    "model": f"models/{DEFAULT_GEMINI_EMBEDDING_MODEL}",
                    "content": {"parts": [{"text": text}]},
                }
                for text in texts
            ]
        }

        try:
            async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                response = await client.post(
                    url,
                    headers={"x-goog-api-key": self.api_key},
                    json=payload,
                )
                if response.status_code >= 400:
                    raise RuntimeError(
                        f"Gemini API HTTP {response.status_code}: {response.text[:400]}"
                    )
                data = response.json()

            embeddings = [item["values"] for item in data.get("embeddings", [])]
            if len(embeddings) != len(texts):
                raise ValueError("Gemini embedding count mismatch.")
            return embeddings
        except Exception as e:
            logger.error(f"Error generating Gemini embeddings: {e}")
            # Deterministic fallback pseudo-embedding (1024-dim) if offline or API limit
            embeddings = []
            for text in texts:
                h = hashlib.sha256(text.encode()).digest()
                pseudo = [(float(b) / 255.0 - 0.5) for b in (h * 32)[:1024]]
                embeddings.append(pseudo)
            return embeddings

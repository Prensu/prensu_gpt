import json
import logging
from httpx import RequestError, HTTPStatusError
from pydantic import ValidationError

from src.chatbot.clients.httpx_client import httpx_client
from src.chatbot.config.settings import settings
from src.chatbot.schemas.llm_schema import GeminiRequest, GeminiContent, GeminiPart

logger = logging.getLogger(__name__)


class GeminiRateLimitError(Exception):
    """Raised when Gemini returns HTTP 429 Too Many Requests"""
    pass


async def call_llm_gemini(prompt: str, thinking: bool = False) -> str:
    # When thinking is enabled, use the thinking-capable model
    model = settings.GEMINI_THINKING_MODEL if thinking else settings.GEMINI_MODEL

    try:
        payload_dict = {
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ]
        }

        # Add thinkingConfig when thinking mode is on
        if thinking:
            payload_dict["generationConfig"] = {
                "thinkingConfig": {
                    "thinkingBudget": -1  # -1 = dynamic / unlimited thinking
                }
            }

        payload = GeminiRequest(**payload_dict)
        logger.debug("Gemini Request Validated: model=%s thinking=%s", model, thinking)
    except ValidationError as e:
        logger.exception("Gemini request validation failed")
        raise Exception(f"Gemini request validation error: {e}")

    url = f"{settings.GEMINI_URL}/models/{model}:generateContent"

    headers = {
        "x-goog-api-key": settings.GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    logger.debug(
        "Sending Gemini request url=%s model=%s thinking=%s",
        url,
        model,
        thinking,
    )

    # Build request body — GeminiRequest only covers contents, merge generationConfig separately
    request_body = payload.model_dump()
    if thinking:
        request_body["generationConfig"] = payload_dict["generationConfig"]

    try:
        response = await httpx_client.post(url, json=request_body, headers=headers)
        logger.debug("Gemini Response status: %s", response.status_code)

        if response.status_code == 429:
            raise GeminiRateLimitError("Gemini API rate limit exceeded")

        response.raise_for_status()
        data = response.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]

    except RequestError as e:
        logger.exception("Gemini network request failed")
        raise Exception(f"Gemini network error: {e}")

    except HTTPStatusError as e:
        logger.exception("Gemini HTTP error")
        raise Exception(f"Gemini HTTP error: {e}")


async def stream_llm_gemini(prompt: str, thinking: bool = False):
    """Async generator that yields text tokens as they stream from Gemini."""
    model = settings.GEMINI_THINKING_MODEL if thinking else settings.GEMINI_MODEL

    request_body = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    if thinking:
        request_body["generationConfig"] = {
            "thinkingConfig": {"thinkingBudget": -1}
        }

    # streamGenerateContent with alt=sse returns Server-Sent Events
    url = f"{settings.GEMINI_URL}/models/{model}:streamGenerateContent?alt=sse"
    headers = {
        "x-goog-api-key": settings.GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    logger.debug("Starting Gemini stream: model=%s thinking=%s", model, thinking)

    try:
        async with httpx_client.stream("POST", url, json=request_body, headers=headers) as response:
            if response.status_code == 429:
                raise GeminiRateLimitError("Gemini API rate limit exceeded")
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[6:]  # strip "data: " prefix
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    token = (
                        chunk["candidates"][0]["content"]["parts"][0].get("text", "")
                    )
                    if token:
                        yield token
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue  # skip malformed or thought-only chunks

    except RequestError as e:
        logger.exception("Gemini stream network request failed")
        raise Exception(f"Gemini network error: {e}")

    except HTTPStatusError as e:
        logger.exception("Gemini stream HTTP error")
        raise Exception(f"Gemini HTTP error: {e}")

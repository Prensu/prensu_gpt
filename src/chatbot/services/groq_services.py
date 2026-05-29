import json
import logging
from httpx import RequestError, HTTPStatusError
from pydantic import ValidationError

from src.chatbot.clients.httpx_client import httpx_client
from src.chatbot.config.settings import settings
from src.chatbot.schemas.llm_schema import GroqRequest, Message

logger = logging.getLogger(__name__)


class GroqRateLimitError(Exception):
    """Raised when Groq returns HTTP 429"""
    pass


async def call_llm_groq(prompt: str, thinking: bool = False) -> str:
    # When thinking is enabled, use the reasoning model instead
    model = settings.GROQ_THINKING_MODEL if thinking else settings.GROQ_MODEL

    try:
        payload_dict = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": settings.temperature,
            "max_tokens": settings.max_tokens,
        }
        payload = GroqRequest(**payload_dict)
        logger.debug("Groq request validated: model=%s thinking=%s", payload.model, thinking)
    except ValidationError as e:
        logger.exception("Groq request validation failed")
        raise Exception(f"Groq request validation error: {e}")

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    logger.debug(
        "Sending Groq request url=%s model=%s thinking=%s",
        settings.GROQ_URL,
        model,
        thinking,
    )

    try:
        response = await httpx_client.post(
            settings.GROQ_URL, json=payload.model_dump(), headers=headers
        )

        logger.debug("Groq response status=%s", response.status_code)

        if response.status_code == 429:
            raise GroqRateLimitError("Groq rate limit reached")

        response.raise_for_status()

        data = response.json()
        logger.debug("Groq response data=%s", data)

        return data["choices"][0]["message"]["content"]

    except RequestError as e:
        logger.exception("Groq network request failed")
        raise Exception(f"Groq network error: {e}")

    except HTTPStatusError as e:
        logger.exception("Groq HTTP error detected")
        raise Exception(f"Groq HTTP error: {e}")


async def stream_llm_groq(prompt: str, thinking: bool = False):
    """Async generator that yields text tokens as they stream from Groq."""
    model = settings.GROQ_THINKING_MODEL if thinking else settings.GROQ_MODEL

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "stream": True,
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    logger.debug("Starting Groq stream: model=%s thinking=%s", model, thinking)

    try:
        async with httpx_client.stream("POST", settings.GROQ_URL, json=payload, headers=headers) as response:
            if response.status_code == 429:
                raise GroqRateLimitError("Groq rate limit reached")
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[6:]  # strip "data: " prefix
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    token = chunk["choices"][0]["delta"].get("content", "")
                    if token:
                        yield token
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue  # skip malformed chunks

    except RequestError as e:
        logger.exception("Groq stream network request failed")
        raise Exception(f"Groq network error: {e}")

    except HTTPStatusError as e:
        logger.exception("Groq stream HTTP error")
        raise Exception(f"Groq HTTP error: {e}")

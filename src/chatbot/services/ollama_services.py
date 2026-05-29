import logging
from ollama import AsyncClient
from pydantic import ValidationError

from src.chatbot.config.settings import settings
from src.chatbot.schemas.llm_schema import OllamaRequest

logger = logging.getLogger(__name__)


class OllamaRateLimitError(Exception):
    """Raised when Ollama returns rate limit error"""
    pass


class OllamaAuthError(Exception):
    """Raised when Ollama authentication fails"""
    pass


# Build headers conditionally — local Ollama has no API key
_ollama_headers = {}
if settings.OLLAMA_API_KEY:
    _ollama_headers["Authorization"] = f"Bearer {settings.OLLAMA_API_KEY}"

client = AsyncClient(
    host=settings.OLLAMA_BASE_URL,
    headers=_ollama_headers,
)


async def call_llm_ollama(prompt: str, thinking: bool = False) -> str:
    # When thinking is enabled, use the thinking-capable model (e.g. deepseek-r1)
    model = settings.OLLAMA_THINKING_MODEL if thinking else settings.OLLAMA_MODEL

    try:
        payload_dict = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }
        payload = OllamaRequest(**payload_dict)
        logger.debug("Ollama request validated: model=%s thinking=%s", payload.model, thinking)
    except ValidationError as e:
        logger.exception("Ollama request validation failed")
        raise Exception(f"Ollama request validation error: {e}")

    logger.debug(
        "Sending Ollama request model=%s thinking=%s",
        model,
        thinking,
    )

    try:
        response = await client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            think=thinking,   # Ollama native think flag (supported by deepseek-r1, qwq, etc.)
        )

        logger.debug("Ollama response data=%s", response)

        return response["message"]["content"]

    except Exception as e:
        logger.exception("Ollama request failed")
        error_msg = str(e).lower()

        if "429" in error_msg or "rate limit" in error_msg:
            raise OllamaRateLimitError("Ollama rate limit reached")

        if "401" in error_msg or "unauthorized" in error_msg:
            raise OllamaAuthError("Ollama authentication failed")

        raise Exception(f"Ollama error: {e}")


async def stream_llm_ollama(prompt: str, thinking: bool = False):
    """Async generator that yields text tokens as they stream from Ollama."""
    model = settings.OLLAMA_THINKING_MODEL if thinking else settings.OLLAMA_MODEL

    logger.debug("Starting Ollama stream: model=%s thinking=%s", model, thinking)

    try:
        async for chunk in await client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=True,
            think=thinking,
        ):
            token = chunk["message"].get("content", "")
            if token:
                yield token

    except Exception as e:
        logger.exception("Ollama stream request failed")
        error_msg = str(e).lower()

        if "429" in error_msg or "rate limit" in error_msg:
            raise OllamaRateLimitError("Ollama rate limit reached")

        if "401" in error_msg or "unauthorized" in error_msg:
            raise OllamaAuthError("Ollama authentication failed")

        raise Exception(f"Ollama error: {e}")

import logging
import time
from pydantic import ValidationError

from src.chatbot.services.groq_services import call_llm_groq, stream_llm_groq
from src.chatbot.services.gemini_services import call_llm_gemini, stream_llm_gemini
from src.chatbot.services.ollama_services import call_llm_ollama, stream_llm_ollama

from src.chatbot.schemas.llm_schema import LLMResponse, UserInput

logger = logging.getLogger(__name__)


async def call_llm_direct(prompt: str, provider: str, thinking: bool = False) -> LLMResponse:
    """Call a specific LLM provider directly, no fallback."""
    try:
        validated_input = UserInput(prompt=prompt)
        logger.info("User input validated: length=%d", len(validated_input.prompt))
    except ValidationError as e:
        logger.exception("User input validation failed")
        raise Exception(f"Invalid prompt: {e}")

    logger.info("call_llm_direct received prompt, provider=%s, thinking=%s", provider, thinking)
    start = time.time()

    if provider == "groq":
        result = await call_llm_groq(prompt, thinking=thinking)
    elif provider == "gemini":
        result = await call_llm_gemini(prompt, thinking=thinking)
    elif provider == "ollama":
        result = await call_llm_ollama(prompt, thinking=thinking)
    else:
        raise ValueError(f"Unsupported provider: {provider!r}. Choose groq, gemini, or ollama.")

    latency_ms = round((time.time() - start) * 1000, 2)
    logger.info("%s provided response in %sms", provider.capitalize(), latency_ms)

    return LLMResponse(
        provider=provider,
        response=result,
        latency_ms=latency_ms,
    )


async def call_llm_with_fallback(prompt: str, thinking: bool = False) -> LLMResponse:
    """Try Groq → Gemini → Ollama, returning the first successful response."""
    try:
        validated_input = UserInput(prompt=prompt)
        logger.info("User input validated: length=%d", len(validated_input.prompt))
    except ValidationError as e:
        logger.exception("User input validation failed")
        raise Exception(f"Invalid prompt: {e}")

    logger.info("call_llm_with_fallback received prompt (thinking=%s)", thinking)
    start = time.time()

    # ── 1. Groq ──────────────────────────────────────────────────────────────
    try:
        result = await call_llm_groq(prompt, thinking=thinking)
        latency_ms = round((time.time() - start) * 1000, 2)
        logger.info("Groq provided response in %sms", latency_ms)
        return LLMResponse(provider="groq", response=result, latency_ms=latency_ms)

    except Exception as exc:
        logger.warning("Groq failed, trying Gemini: %s", exc)

    # ── 2. Gemini ─────────────────────────────────────────────────────────────
    try:
        result = await call_llm_gemini(prompt, thinking=thinking)
        latency_ms = round((time.time() - start) * 1000, 2)
        logger.info("Gemini provided response in %sms", latency_ms)
        return LLMResponse(provider="gemini", response=result, latency_ms=latency_ms)

    except Exception as exc:
        logger.warning("Gemini failed, trying Ollama: %s", exc)

    # ── 3. Ollama (last resort) ───────────────────────────────────────────────
    result = await call_llm_ollama(prompt, thinking=thinking)
    latency_ms = round((time.time() - start) * 1000, 2)
    logger.info("Ollama provided response in %sms", latency_ms)
    return LLMResponse(provider="ollama", response=result, latency_ms=latency_ms)


async def stream_llm_direct(prompt: str, provider: str, thinking: bool = False):
    """Stream tokens from a specific LLM provider."""
    try:
        validated_input = UserInput(prompt=prompt)
        logger.info("User input validated for stream: length=%d", len(validated_input.prompt))
    except ValidationError as e:
        logger.exception("User input validation failed")
        raise Exception(f"Invalid prompt: {e}")

    logger.info("stream_llm_direct: provider=%s thinking=%s", provider, thinking)

    if provider == "groq":
        async for token in stream_llm_groq(prompt, thinking=thinking):
            yield token
    elif provider == "gemini":
        async for token in stream_llm_gemini(prompt, thinking=thinking):
            yield token
    elif provider == "ollama":
        async for token in stream_llm_ollama(prompt, thinking=thinking):
            yield token
    else:
        raise ValueError(f"Unsupported provider: {provider!r}. Choose groq, gemini, or ollama.")


async def stream_llm_with_fallback(prompt: str, thinking: bool = False):
    """Stream tokens trying Groq → Gemini → Ollama, using first that succeeds."""
    try:
        validated_input = UserInput(prompt=prompt)
        logger.info("User input validated for stream fallback: length=%d", len(validated_input.prompt))
    except ValidationError as e:
        logger.exception("User input validation failed")
        raise Exception(f"Invalid prompt: {e}")

    # ── 1. Try Groq ───────────────────────────────────────────────────────────
    try:
        logger.info("stream_llm_with_fallback: trying Groq")
        async for token in stream_llm_groq(prompt, thinking=thinking):
            yield token
        return  # success — stop here
    except Exception as exc:
        logger.warning("Groq stream failed, trying Gemini: %s", exc)

    # ── 2. Try Gemini ─────────────────────────────────────────────────────────
    try:
        logger.info("stream_llm_with_fallback: trying Gemini")
        async for token in stream_llm_gemini(prompt, thinking=thinking):
            yield token
        return  # success — stop here
    except Exception as exc:
        logger.warning("Gemini stream failed, trying Ollama: %s", exc)

    # ── 3. Ollama (last resort) ───────────────────────────────────────────────
    logger.info("stream_llm_with_fallback: trying Ollama")
    async for token in stream_llm_ollama(prompt, thinking=thinking):
        yield token

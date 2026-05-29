import asyncio
import argparse
import logging
import sys
import time
from pydantic import ValidationError

from src.chatbot.config.logging_config import setup_logging
from src.chatbot.config.settings import get_settings
from src.chatbot.router.llm_router import (
    call_llm_direct,
    call_llm_with_fallback,
    stream_llm_direct,
    stream_llm_with_fallback,
)

logger = logging.getLogger(__name__)


def arg_parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LLM Chatbot CLI")
    parser.add_argument(
        "--provider",
        type=str,
        choices=["groq", "gemini", "ollama"],
        default=None,
        help="Choose an LLM provider (groq | gemini | ollama). Omit to use auto-fallback.",
    )
    parser.add_argument(
        "--thinking",
        action="store_true",
        default=False,
        help="Enable thinking/reasoning mode (uses reasoning models where supported).",
    )
    return parser.parse_args()


def validate_configuration() -> bool:
    """Validate application configuration at startup."""
    try:
        settings = get_settings()
        logger.info("Configuration validated successfully")
        return True
    except ValidationError as e:
        print("\n❌ Configuration Error:")
        for error in e.errors():
            field = error.get("loc", ("unknown",))[0]
            msg = error.get("msg", "Unknown error")
            print(f"  - {field}: {msg}")
        print("\nPlease check your .env file and try again.\n")
        logger.exception("Configuration validation failed")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error during configuration: {e}\n")
        logger.exception("Unexpected configuration error")
        return False


async def chat_loop(provider: str | None, thinking: bool) -> None:
    logger.info(
        "Starting LLM chat loop (provider=%s, thinking=%s)",
        provider or "auto-fallback",
        thinking,
    )

    print("\n--- LLM Chat ---")
    if provider:
        print(f"Provider : {provider.upper()}")
    else:
        print("Provider : Auto-fallback (Groq → Gemini → Ollama)")
    print(f"Thinking : {'ON 🧠' if thinking else 'OFF'}")
    print('Type "exit" to quit\n')

    while True:
        try:
            user_input = input("User: ").strip()
        except EOFError:
            # Terminal closed or piped input ended — exit gracefully
            logger.info("EOFError on input — exiting chat loop")
            print("\nGoodbye, Have a nice day")
            break

        if user_input.lower() == "exit":
            logger.info("Exiting LLM chat loop")
            print("Goodbye, Have a nice day")
            break

        if not user_input:
            continue

        logger.info("Received user prompt: %s", user_input)

        try:
            provider_label = provider if provider else "auto"
            print(f"AI [{provider_label}]: ", end="", flush=True)

            start_time = time.monotonic()
            if provider is not None:
                async for token in stream_llm_direct(user_input, provider, thinking=thinking):
                    print(token, end="", flush=True)
            else:
                async for token in stream_llm_with_fallback(user_input, thinking=thinking):
                    print(token, end="", flush=True)

            elapsed_ms = round((time.monotonic() - start_time) * 1000, 2)
            print(f"\n[{elapsed_ms}ms]\n")
            logger.info(
                "Stream complete: provider=%s latency_ms=%s",
                provider_label,
                elapsed_ms,
            )

        except ValueError as e:
            logger.exception("Validation error")
            print(f"\n❌ Validation Error: {e}\nPlease check your input and try again.\n")
        except Exception as e:
            logger.exception("Error during API call")
            print(f"\n❌ Error: {e}\nPlease try again.\n")


if __name__ == "__main__":
    setup_logging()

    args = arg_parse()
    provider = args.provider
    thinking = args.thinking

    logger.info("Selected LLM provider: %s | thinking: %s", provider or "auto-fallback", thinking)
    if provider:
        print(f"Selected provider: {provider}")
    else:
        print("No provider selected — using auto-fallback (Groq → Gemini → Ollama)")

    if not validate_configuration():
        sys.exit(1)

    asyncio.run(chat_loop(provider, thinking))
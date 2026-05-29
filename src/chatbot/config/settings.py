from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    app_name: str = "prensu_gpt"

    debug: bool = False

    temperature: float = Field(default=0.7, ge=0, le=2)

    max_tokens: int = Field(default=2000, gt=0)

    LOG_LEVEL: str = "INFO"
    LOG_FILE_PATH: str = "logs/prensu_gpt.log"

    HTTP_MAX_CONNECTIONS: int = 100
    HTTP_KEEPALIVE_CONNECTIONS: int = 20

    GROQ_URL: str = "https://api.groq.com/openai/v1/chat/completions"
    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    GROQ_THINKING_MODEL: str = "deepseek-r1-distill-llama-70b"  # Groq reasoning model

    GEMINI_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-3.5-flash"
    GEMINI_THINKING_MODEL: str = "gemini-3.5-pro"  # Gemini thinking model

    # Optional — empty means local Ollama with no auth
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_API_KEY: Optional[str] = None
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_THINKING_MODEL: str = "deepseek-r1:7b"  # Ollama reasoning model (pull separately)

    def model_post_init(self, __context) -> None:
        # If OLLAMA_BASE_URL came in blank from .env, reset to default
        if not self.OLLAMA_BASE_URL or not self.OLLAMA_BASE_URL.strip():
            object.__setattr__(self, "OLLAMA_BASE_URL", "http://localhost:11434")

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @field_validator("GROQ_API_KEY", "GEMINI_API_KEY")
    @classmethod
    def validate_api_keys(cls, v: str, info) -> str:
        if not v or not v.strip():
            field_name = info.field_name
            raise ValueError(f"{field_name} is missing or empty. Check your .env file.")
        return v

    @field_validator("GROQ_URL", "GEMINI_URL", "OLLAMA_BASE_URL")
    @classmethod
    def validate_urls(cls, v: str, info) -> str:
        # Allow blank OLLAMA_BASE_URL — model_post_init will set the default
        if not v or not v.strip():
            return v
        if not v.startswith(("http://", "https://")):
            field_name = info.field_name
            raise ValueError(f"{field_name} must start with http:// or https://")
        return v


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()

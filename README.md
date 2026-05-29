# PrensuGPT

> A lightweight async CLI chatbot that routes prompts across multiple LLM providers with automatic fallback, real-time streaming, and optional thinking mode.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-package%20manager-purple)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Overview

**PrensuGPT** is a terminal-based AI chatbot built in async Python. It supports three LLM backends — **Groq**, **Google Gemini**, and **Ollama** — and can either target a specific provider or automatically fall back through the chain (Groq → Gemini → Ollama) until one succeeds.

Responses are **streamed token-by-token** to the terminal. A `--thinking` flag switches each provider to a reasoning-focused model for complex queries.

---

## Features

| Feature | Status |
|---|---|
| Multi-provider routing (Groq, Gemini, Ollama) | ✅ |
| Auto-fallback chain (Groq → Gemini → Ollama) | ✅ |
| Token-by-token streaming | ✅ |
| Thinking / reasoning mode | ✅ |
| Full async (`asyncio` + `httpx`) | ✅ |
| Pydantic v2 validation | ✅ |
| Environment config via `.env` | ✅ |
| Dual logging (console + file) | ✅ |
| HTTP/2 support | ✅ |
| Ollama local inference | ✅ |

---

## Project Structure

```text
prensu_gpt/
├── pyproject.toml          # Dependencies & project metadata
├── .env                    # Your API keys (git-ignored)
├── .env.example            # Template for .env
│
├── src/
│   ├── main.py             # CLI entry point — argument parsing & chat loop
│   └── chatbot/
│       ├── clients/        # Shared httpx.AsyncClient (HTTP/2)
│       ├── config/         # Settings (pydantic-settings) & logging
│       ├── router/         # Provider routing & fallback logic
│       ├── schemas/        # Pydantic models for all I/O
│       └── services/       # One file per provider (Groq, Gemini, Ollama)
│
├── tests/
│   └── test_ollama.py      # Integration test (requires running Ollama)
└── logs/
    └── prensu_gpt.log      # Auto-created at runtime
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/<your-username>/prensu_gpt.git
cd prensu_gpt
uv sync
```

### 2. Set up environment

```bash
cp .env.example .env
```

Open `.env` and add your API keys:

```env
GROQ_API_KEY=gsk_...
GEMINI_API_KEY=...
```

### 3. (Optional) Set up Ollama for local inference

```bash
ollama pull llama3.2:3b        # default model
ollama pull deepseek-r1:7b     # thinking model
```

### 4. Run

```bash
# Auto-fallback mode
uv run python -m src.main

# Target a specific provider
uv run python -m src.main --provider groq
uv run python -m src.main --provider gemini
uv run python -m src.main --provider ollama

# Enable thinking mode
uv run python -m src.main --provider groq --thinking
```

---

## CLI Flags

| Flag | Description |
|---|---|
| `--provider groq\|gemini\|ollama` | Target a specific provider. Omit to use auto-fallback. |
| `--thinking` | Use the reasoning model for the selected provider. |

**Thinking models used:**

| Provider | Normal Model | Thinking Model |
|---|---|---|
| Groq | `llama-3.1-8b-instant` | `deepseek-r1-distill-llama-70b` |
| Gemini | `gemini-2.0-flash` | `gemini-2.5-flash-preview-05-20` |
| Ollama | `llama3.2:3b` | `deepseek-r1:7b` |

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ | — | From [console.groq.com](https://console.groq.com) |
| `GEMINI_API_KEY` | ✅ | — | From [aistudio.google.com](https://aistudio.google.com) |
| `GROQ_MODEL` | No | `llama-3.1-8b-instant` | Default Groq model |
| `GEMINI_MODEL` | No | `gemini-2.0-flash` | Default Gemini model |
| `OLLAMA_MODEL` | No | `llama3.2:3b` | Default Ollama model |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Ollama server address |
| `temperature` | No | `0.7` | Sampling temperature |
| `max_tokens` | No | `2000` | Max tokens per response |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

> `GROQ_API_KEY` and `GEMINI_API_KEY` are validated at startup — the app exits with a clear error if either is missing.

---

## Testing

```bash
uv run pytest          # Run all tests
uv run pytest -v       # Verbose output
```

> ⚠️ `test_ollama.py` is an integration test — it requires a running Ollama instance with `llama3.2:3b` pulled.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `GROQ_API_KEY is missing` | Copy `.env.example` → `.env` and fill in your key |
| `model not found (404)` | Run `ollama pull <model-name>` |
| Ollama connection refused | Start Ollama with `ollama serve` |
| Groq rate limit reached | Wait and retry, or switch provider |
| Slow responses with `--thinking` | Expected — reasoning models do more computation |

---

## License

MIT © 2026 PrensuGPT Contributors

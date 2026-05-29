# PrensuGPT

> A lightweight, async CLI chatbot that routes prompts across multiple LLM providers with automatic fallback, real-time streaming, and optional reasoning (thinking) mode.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-package%20manager-purple)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-red)
![HTTPX](https://img.shields.io/badge/HTTPX-async-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Overview

**PrensuGPT** (`prensu-gpt`) is a terminal-based AI chatbot built entirely in async Python. It abstracts over three LLM backends — **Groq**, **Google Gemini**, and **Ollama** — behind a unified router that can either target a specific provider directly or cascade through a priority fallback chain (Groq → Gemini → Ollama) until one succeeds.

Every response is **streamed token-by-token** to the terminal, eliminating the wait for large completions. A **thinking mode** flag switches each provider to a reasoning-focused model for complex or analytical queries.

---

## Features

| Feature | Status | Details |
|---|---|---|
| **Multi-provider routing** | ✅ | Groq, Gemini, Ollama |
| **Auto-fallback chain** | ✅ | Groq → Gemini → Ollama |
| **Streaming responses** | ✅ | Token-by-token via SSE / SDK |
| **Thinking mode** | ✅ | Per-provider reasoning models |
| **Async architecture** | ✅ | Full `asyncio` + `httpx.AsyncClient` |
| **Pydantic v2 validation** | ✅ | Input, request, and settings schemas |
| **Environment configuration** | ✅ | `pydantic-settings` + `.env` |
| **Dual logging** | ✅ | Console + rotating file |
| **Startup config validation** | ✅ | Fails fast with descriptive errors |
| **HTTP/2 support** | ✅ | Via `httpx[http2]` |
| **Ollama local inference** | ✅ | Native Python SDK |
| **Tests** | ⚠️ | One integration test (Ollama only) |
| **Web / API interface** | ❌ | CLI only |

---

## Architecture

```
User (terminal)
    │
    ▼
CLI Entry Point  (src/main.py)
  ├─ Parses --provider, --thinking flags
  ├─ Validates startup configuration
  └─ Runs async chat loop
         │
         ▼
    LLM Router  (src/chatbot/router/llm_router.py)
      ├─ Validates user prompt (UserInput schema)
      ├─ stream_llm_direct()   ── targets one provider
      └─ stream_llm_with_fallback()  ── tries Groq → Gemini → Ollama
              │
    ┌─────────┼─────────┐
    ▼         ▼         ▼
  Groq     Gemini    Ollama
 Service   Service   Service
    │         │         │
  httpx     httpx    Ollama
  (SSE)     (SSE)    Python SDK
    │         │         │
    └─────────┴─────────┘
              │
        Token stream
              │
    print(token, end="", flush=True)
              │
              ▼
         User (terminal)
```

### Request / Response Flow

1. **User** types a prompt in the terminal.
2. **CLI** (`chat_loop`) reads it and calls the appropriate streaming router function.
3. **Router** validates the prompt with Pydantic (`UserInput`) and delegates to the correct provider service.
4. **Service** builds a validated request payload, adds authentication headers, and opens an HTTP stream.
5. **Tokens** arrive as Server-Sent Events (Groq/Gemini) or SDK chunks (Ollama) and are `yield`-ed immediately.
6. **CLI** prints each token with `end=""` and `flush=True` — the user sees words appearing in real time.
7. After the stream ends, total **latency** is printed.

---

## Architecture Diagram

```mermaid
flowchart TD
    User([👤 User Terminal]) --> CLI

    subgraph CLI ["CLI — src/main.py"]
        A[Parse args] --> B[Validate config]
        B --> C[Async chat loop]
    end

    CLI --> Router

    subgraph Router ["Router — llm_router.py"]
        D{Provider\nspecified?}
        D -- Yes --> E[stream_llm_direct]
        D -- No  --> F[stream_llm_with_fallback\nGroq → Gemini → Ollama]
    end

    E --> G[groq_services]
    E --> H[gemini_services]
    E --> I[ollama_services]
    F --> G
    F --> H
    F --> I

    subgraph Services
        G["groq_services.py\nhttpx SSE stream"]
        H["gemini_services.py\nhttpx SSE stream"]
        I["ollama_services.py\nOllama Python SDK"]
    end

    G --> GroqAPI["☁️ Groq API\napi.groq.com"]
    H --> GeminiAPI["☁️ Gemini API\ngenerativelanguage.googleapis.com"]
    I --> OllamaLocal["🖥️ Ollama\nlocalhost:11434"]

    GroqAPI -- token stream --> G
    GeminiAPI -- token stream --> H
    OllamaLocal -- token stream --> I

    G --> User
    H --> User
    I --> User
```

---

## Streaming Sequence Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant CLI as CLI (main.py)
    participant R as Router
    participant S as Service (e.g. Groq)
    participant API as LLM API

    U->>CLI: Type prompt
    CLI->>R: stream_llm_direct(prompt, provider)
    R->>R: Validate prompt (UserInput)
    R->>S: stream_llm_groq(prompt)
    S->>API: POST /chat/completions (stream: true)
    loop Token stream (SSE)
        API-->>S: data: {"choices":[{"delta":{"content":"Hello"}}]}
        S-->>R: yield "Hello"
        R-->>CLI: yield "Hello"
        CLI-->>U: print("Hello", end="", flush=True)
    end
    API-->>S: data: [DONE]
    CLI-->>U: print("\n[593ms]\n")
```

---

## Project Structure

```text
prensu_gpt/
│
├── main.py                        # Root stub (placeholder)
├── pyproject.toml                 # Project metadata & dependencies (uv/pip)
├── .python-version                # Pinned to Python 3.14
├── .env                           # Local secrets (git-ignored)
├── .env.example                   # Template for environment variables
├── .gitignore
│
├── src/
│   ├── __init__.py
│   ├── main.py                    # ★ True entry point — CLI, chat loop
│   │
│   └── chatbot/
│       ├── __init__.py
│       │
│       ├── clients/
│       │   └── httpx_client.py    # Shared AsyncClient singleton (HTTP/2)
│       │
│       ├── config/
│       │   ├── settings.py        # Pydantic Settings — all env vars
│       │   └── logging_config.py  # Dual-handler logging setup
│       │
│       ├── router/
│       │   └── llm_router.py      # Provider routing & fallback logic
│       │
│       ├── schemas/
│       │   └── llm_schema.py      # Pydantic models for all I/O
│       │
│       └── services/
│           ├── groq_services.py   # Groq API — standard + streaming
│           ├── gemini_services.py # Gemini API — standard + streaming
│           └── ollama_services.py # Ollama SDK — standard + streaming
│
├── tests/
│   └── test_ollama.py             # Integration test for Ollama service
│
└── logs/
    └── prensu_gpt.log             # Runtime log file (auto-created)
```

### Folder Responsibilities

| Folder | Responsibility |
|---|---|
| `src/` | Application source root |
| `src/main.py` | CLI entrypoint: argument parsing, config validation, async chat loop |
| `chatbot/clients/` | Shared HTTP client — one `httpx.AsyncClient` instance reused across all requests |
| `chatbot/config/` | Application configuration: Pydantic settings loaded from `.env`, logging setup |
| `chatbot/router/` | Central routing logic — directs prompts to the right provider service |
| `chatbot/schemas/` | All Pydantic models: user input, API request/response payloads |
| `chatbot/services/` | One file per provider — builds payloads, calls APIs, parses responses |
| `tests/` | Test suite (currently one Ollama integration test) |
| `logs/` | Auto-created log directory |

---

## Technology Stack

| Technology | Version | Purpose |
|---|---|---|
| **Python** | ≥ 3.11 (pinned 3.14) | Application runtime |
| **asyncio** | stdlib | Async I/O event loop for the chat loop and HTTP calls |
| **HTTPX** | ≥ 0.28.1 | Async HTTP client with HTTP/2 and streaming support |
| **Pydantic** | ≥ 2.0.0 | Data validation for user input, API payloads, and responses |
| **pydantic-settings** | ≥ 2.0.0 | Environment variable management via `.env` |
| **ollama** | ≥ 0.1.0 | Official Ollama Python SDK for local model inference |
| **uv** | latest | Fast package manager and virtual environment tool |
| **pytest** | ≥ 9.0.3 | Test framework |
| **pytest-asyncio** | ≥ 1.4.0 | Async test support (`asyncio_mode = "auto"`) |
| **ruff** | via pyproject | Code linter (line length 88) |

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/prensu_gpt.git
cd prensu_gpt
```

### 2. Install `uv` (if not already installed)

```bash
# macOS / Linux
curl -Lsf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 3. Install Dependencies

```bash
uv sync
```

This creates a `.venv` and installs all dependencies from `pyproject.toml` automatically.

### 4. Create Your Environment File

```bash
cp .env.example .env
```

Then open `.env` and fill in your API keys:

```env
GROQ_API_KEY=gsk_your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
```

### 5. (Optional) Set Up Ollama for Local Inference

Install Ollama from [https://ollama.com](https://ollama.com), then pull the models:

```bash
# Standard model (default)
ollama pull llama3.2:3b

# Thinking/reasoning model
ollama pull deepseek-r1:7b

# Lighter alternative for thinking mode (~1GB)
ollama pull deepseek-r1:1.5b
```

Verify Ollama is running:

```bash
ollama list
```

### 6. Run the Chatbot

```bash
# Auto-fallback mode (Groq → Gemini → Ollama)
uv run python -m src.main

# Target a specific provider
uv run python -m src.main --provider groq
uv run python -m src.main --provider gemini
uv run python -m src.main --provider ollama

# Enable thinking/reasoning mode
uv run python -m src.main --provider groq --thinking
uv run python -m src.main --provider gemini --thinking
uv run python -m src.main --provider ollama --thinking
```

---

## Environment Variables

All variables are loaded from `.env` via `pydantic-settings`. Required variables must be set before running.

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ Yes | — | Groq API key from [console.groq.com](https://console.groq.com) |
| `GROQ_URL` | No | `https://api.groq.com/openai/v1/chat/completions` | Groq completions endpoint |
| `GROQ_MODEL` | No | `llama-3.1-8b-instant` | Default Groq model |
| `GROQ_THINKING_MODEL` | No | `deepseek-r1-distill-llama-70b` | Groq model used when `--thinking` is enabled |
| `GEMINI_API_KEY` | ✅ Yes | — | Gemini API key from [aistudio.google.com](https://aistudio.google.com) |
| `GEMINI_URL` | No | `https://generativelanguage.googleapis.com/v1beta` | Gemini base URL |
| `GEMINI_MODEL` | No | `gemini-2.0-flash` | Default Gemini model |
| `GEMINI_THINKING_MODEL` | No | `gemini-2.5-flash-preview-05-20` | Gemini model used when `--thinking` is enabled |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Ollama server address |
| `OLLAMA_API_KEY` | No | *(empty)* | Optional API key for remote/secured Ollama |
| `OLLAMA_MODEL` | No | `llama3.2:3b` | Default Ollama model |
| `OLLAMA_THINKING_MODEL` | No | `deepseek-r1:7b` | Ollama model used when `--thinking` is enabled |
| `temperature` | No | `0.7` | Sampling temperature (0.0 – 2.0) |
| `max_tokens` | No | `2000` | Maximum tokens per response |
| `LOG_LEVEL` | No | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `LOG_FILE_PATH` | No | `logs/prensu_gpt.log` | Path to the log file |
| `HTTP_MAX_CONNECTIONS` | No | `100` | Max connections in the httpx connection pool |
| `HTTP_KEEPALIVE_CONNECTIONS` | No | `20` | Max keepalive connections |

> **Note:** `GROQ_API_KEY` and `GEMINI_API_KEY` are validated at startup. The app will exit with a descriptive error if either is missing or blank.

---

## CLI Reference

### `--provider`

Selects which LLM provider to use. When omitted, the auto-fallback chain is used.

| Value | Provider | API Type |
|---|---|---|
| `groq` | Groq Cloud | REST (OpenAI-compatible) |
| `gemini` | Google Gemini | REST (Google AI) |
| `ollama` | Ollama (local) | Ollama Python SDK |

```bash
uv run python -m src.main --provider groq
uv run python -m src.main --provider gemini
uv run python -m src.main --provider ollama

# Omit for auto-fallback:
uv run python -m src.main
```

**Auto-fallback behaviour:** When no `--provider` is given, the router tries Groq first, falls back to Gemini if Groq fails, then falls back to Ollama as a last resort. This applies to both streaming and non-streaming modes.

---

### `--thinking`

Enables reasoning/thinking mode. When set, each provider switches to a more capable reasoning model designed for step-by-step analysis.

```bash
uv run python -m src.main --provider groq --thinking
```

| Provider | Normal Model | Thinking Model |
|---|---|---|
| Groq | `llama-3.1-8b-instant` | `deepseek-r1-distill-llama-70b` |
| Gemini | `gemini-2.0-flash` | `gemini-2.5-flash-preview-05-20` |
| Ollama | `llama3.2:3b` | `deepseek-r1:7b` |

> Gemini thinking mode also sets `thinkingConfig.thinkingBudget: -1` (dynamic/unlimited reasoning budget).

---

## Example Chat Sessions

### Standard Mode

```text
--- LLM Chat ---
Provider : GROQ
Thinking : OFF
Type "exit" to quit

User: What is async programming?
AI [groq]: Async programming is a paradigm that allows a program to perform
multiple tasks concurrently without blocking the main execution thread.
Instead of waiting for a slow operation (like a network call or file read)
to complete, the program can continue doing other work...
[731ms]

User: exit
Goodbye, Have a nice day
```

### Auto-Fallback Mode

```text
--- LLM Chat ---
Provider : Auto-fallback (Groq → Gemini → Ollama)
Thinking : OFF
Type "exit" to quit

User: Explain recursion
AI [auto]: Recursion is a technique where a function calls itself to solve
a smaller instance of the same problem...
[612ms]
```

### Thinking Mode

```text
--- LLM Chat ---
Provider : GROQ
Thinking : ON 🧠
Type "exit" to quit

User: What are the trade-offs between SQL and NoSQL databases?
AI [groq]: Let me think through this carefully...

SQL databases offer ACID compliance, strong consistency, and a mature
ecosystem. NoSQL trades some of these guarantees for horizontal scalability
and flexible schemas...
[2840ms]
```

---

## Provider Architecture

### Router (`llm_router.py`)

The router is the single coordination layer between the CLI and the provider services. It exposes four functions:

| Function | Type | Description |
|---|---|---|
| `call_llm_direct(prompt, provider, thinking)` | `async def` → `LLMResponse` | Calls one provider, no fallback |
| `call_llm_with_fallback(prompt, thinking)` | `async def` → `LLMResponse` | Groq → Gemini → Ollama fallback (non-streaming) |
| `stream_llm_direct(prompt, provider, thinking)` | `async generator` | Streams from one provider |
| `stream_llm_with_fallback(prompt, thinking)` | `async generator` | Streaming fallback chain |

All four functions validate the prompt with the `UserInput` Pydantic model before delegating.

### Service Layer

Each service file has two functions — one for standard (full) responses and one for streaming:

| Service | Non-streaming | Streaming | Transport |
|---|---|---|---|
| `groq_services.py` | `call_llm_groq()` | `stream_llm_groq()` | `httpx` + SSE |
| `gemini_services.py` | `call_llm_gemini()` | `stream_llm_gemini()` | `httpx` + SSE |
| `ollama_services.py` | `call_llm_ollama()` | `stream_llm_ollama()` | Ollama Python SDK |

### HTTP Client (`httpx_client.py`)

A single `httpx.AsyncClient` instance is created at import time and shared across all service modules. This avoids the overhead of creating a new TCP connection per request.

```python
# Configuration
timeout  = connect=10s, read=30s, write=30s, pool=50s
limits   = max_connections=100, max_keepalive=20
http2    = True
```

---

## Thinking Mode — Internal Implementation

When `--thinking` is passed:

1. **CLI** passes `thinking=True` to the router.
2. **Router** passes `thinking=True` to the service.
3. **Service** selects `settings.{PROVIDER}_THINKING_MODEL` instead of the default model.
4. For **Gemini**, a `generationConfig.thinkingConfig` block is also injected into the request body with `thinkingBudget: -1` (dynamic).
5. For **Groq** and **Ollama**, only the model name changes — the API call itself is identical.

---

## Streaming — Internal Implementation

Groq and Gemini use **Server-Sent Events (SSE)**:

```python
# Service opens a streaming HTTP context
async with httpx_client.stream("POST", url, json=payload, headers=headers) as response:
    async for line in response.aiter_lines():
        if line.startswith("data: "):
            data = line[6:]
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            token = chunk["choices"][0]["delta"].get("content", "")
            if token:
                yield token
```

Ollama uses the **native SDK stream iterator**:

```python
async for chunk in await client.chat(model=model, messages=..., stream=True):
    token = chunk["message"].get("content", "")
    if token:
        yield token
```

The CLI consumes the generator and flushes to stdout immediately:

```python
async for token in stream_llm_direct(prompt, provider):
    print(token, end="", flush=True)
```

---

## Pydantic Schemas

All data structures are validated with Pydantic v2 (`src/chatbot/schemas/llm_schema.py`):

| Schema | Purpose |
|---|---|
| `UserInput` | Validates CLI prompt — min length 1, max length 1000 |
| `Message` | Chat message with role validation (`user`\|`assistant`\|`system`) |
| `GroqRequest` | Groq API request payload |
| `GeminiRequest` / `GeminiContent` / `GeminiPart` | Nested Gemini request structure |
| `OllamaRequest` | Ollama request payload |
| `LLMResponse` | Unified response returned by non-streaming router functions |

---

## Logging

Logging is configured in `src/chatbot/config/logging_config.py` using Python's `dictConfig`.

**Format:** `%(asctime)s [%(levelname)s] %(name)s: %(message)s`

**Handlers:**

| Handler | Destination | Level |
|---|---|---|
| `console` | stdout | Controlled by `LOG_LEVEL` |
| `file` | `logs/prensu_gpt.log` | Controlled by `LOG_LEVEL` |

The log directory is created automatically if it does not exist.

**Key logged events:**

| Event | Level | Logger |
|---|---|---|
| Provider selected at startup | `INFO` | `__main__` |
| Configuration validated | `INFO` | `__main__` |
| User prompt received | `INFO` | `__main__` |
| Input validated | `INFO` | `llm_router` |
| HTTP request sent | `INFO` | `httpx` |
| Stream complete + latency | `INFO` | `__main__` |
| Provider fallback triggered | `WARNING` | `llm_router` |
| Validation failure | `ERROR` | service module |
| Network / HTTP error | `ERROR` | service module |

---

## Error Handling

| Scenario | How It's Handled |
|---|---|
| Missing `GROQ_API_KEY` or `GEMINI_API_KEY` | Pydantic `field_validator` raises `ValueError` at startup; app exits with a readable message |
| Invalid `--provider` value | `argparse` rejects it before the app starts |
| Prompt too short or too long | `UserInput` Pydantic validation raises `ValidationError` in the router |
| Groq HTTP 429 (rate limit) | `GroqRateLimitError` is raised; in fallback mode the next provider is tried |
| Gemini HTTP 429 (rate limit) | `GeminiRateLimitError` is raised; in fallback mode the next provider is tried |
| Ollama 404 (model not found) | `ResponseError` from Ollama SDK → re-raised as `Exception` with descriptive message |
| Ollama 401 (unauthorized) | `OllamaAuthError` is raised |
| Network/connection failure | `httpx.RequestError` is caught and re-raised with context |
| HTTP 4xx / 5xx errors | `httpx.HTTPStatusError` is caught and re-raised with context |
| `EOFError` on stdin | Detected in the chat loop — exits gracefully ("Goodbye") |
| Malformed SSE chunk | Caught silently with `except (json.JSONDecodeError, KeyError, IndexError): continue` |

---

## Testing

The test suite uses **pytest** with **pytest-asyncio** (`asyncio_mode = "auto"`).

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run a specific test file
uv run pytest tests/test_ollama.py -v
```

> ⚠️ The Ollama test (`test_ollama.py`) is an **integration test** — it requires a running Ollama instance with `llama3.2:3b` pulled. It is not mocked.

**Current test coverage:**

| Test | Type | Requirement |
|---|---|---|
| `test_ollama_basic` | Integration | Ollama running + `llama3.2:3b` pulled |

---

## Development Guide

### Adding a New Provider

1. **Create a service file** `src/chatbot/services/myprovider_services.py`:

```python
async def call_llm_myprovider(prompt: str, thinking: bool = False) -> str:
    # Build payload, call API, return response string
    ...

async def stream_llm_myprovider(prompt: str, thinking: bool = False):
    # Async generator — yield tokens
    ...
    yield token
```

2. **Add settings** in `src/chatbot/config/settings.py`:

```python
MYPROVIDER_API_KEY: str
MYPROVIDER_MODEL: str = "default-model"
MYPROVIDER_THINKING_MODEL: str = "thinking-model"
MYPROVIDER_URL: str = "https://api.myprovider.com/..."
```

3. **Register in the router** (`llm_router.py`):

```python
from src.chatbot.services.myprovider_services import call_llm_myprovider, stream_llm_myprovider

# In call_llm_direct / stream_llm_direct:
elif provider == "myprovider":
    result = await call_llm_myprovider(prompt, thinking=thinking)
```

4. **Add to CLI choices** in `src/main.py`:

```python
parser.add_argument("--provider", choices=["groq", "gemini", "ollama", "myprovider"])
```

5. **Write a test** in `tests/test_myprovider.py`.

### Adding a New Configuration Value

Add a field to the `Settings` class in `settings.py`. It is automatically loaded from `.env`:

```python
MY_NEW_SETTING: str = Field(default="default_value", description="...")
```

Access anywhere via `from src.chatbot.config.settings import settings`.

---

## Troubleshooting

| Problem | Cause | Solution |
|---|---|---|
| `GROQ_API_KEY is missing or empty` | `.env` file missing or key not set | Copy `.env.example` to `.env` and add your key |
| `GEMINI_API_KEY is missing or empty` | Same as above | Add `GEMINI_API_KEY=...` to your `.env` |
| `model 'deepseek-r1:7b' not found (404)` | Thinking model not pulled | Run `ollama pull deepseek-r1:7b` |
| `model 'llama3.2:3b' not found (404)` | Default Ollama model not pulled | Run `ollama pull llama3.2:3b` |
| `Groq rate limit reached` | Too many requests to Groq | Wait and retry, or switch provider |
| `Unsupported provider: 'xyz'` | Invalid `--provider` value | Use `groq`, `gemini`, or `ollama` |
| Ollama connection refused | Ollama server not running | Start Ollama: `ollama serve` |
| Responses very slow with `--thinking` | Reasoning models are larger | Expected — reasoning models do more computation |
| Gemini streaming stops mid-response | Network interruption | Re-run the query |
| Logs not appearing | `logs/` directory permissions | Ensure the process can write to the project directory |

---

## Contributing

Contributions are welcome! Please follow this workflow:

```bash
# 1. Fork the repository on GitHub

# 2. Clone your fork
git clone https://github.com/<your-username>/prensu_gpt.git
cd prensu_gpt

# 3. Install dependencies
uv sync

# 4. Create a feature branch
git checkout -b feature/my-new-feature

# 5. Make your changes and test them
uv run pytest -v

# 6. Commit with a clear message
git commit -m "feat: add support for OpenAI provider"

# 7. Push and open a Pull Request
git push origin feature/my-new-feature
```

**Guidelines:**

- Keep line length ≤ 88 characters (enforced by `ruff`).
- All new provider services must include both a standard and a streaming function.
- Add a test for any new service or router functionality.
- Do not commit `.env` or API keys.

---

## License

```
MIT License

Copyright (c) 2026 PrensuGPT Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

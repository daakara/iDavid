"""
LLM Service — unified interface over LiteLLM + llama-cpp-python.

Supports:
  - Google Gemini (primary, via LLM_PROVIDER=gemini)
  - Ollama local models (fallback, via LLM_PROVIDER=ollama)
  - Anthropic Claude (critique/modify, always via ANTHROPIC_API_KEY if set)
  - OpenAI GPT-4o (optional drop-in)
  - llama-cpp-python (self-contained in-process, via LLM_PROVIDER=llamacpp)
    → No external server. Loads GGUF model into Python process.
    → Set LLAMACPP_MODEL_PATH=models/qwen2.5-3b-instruct-q4_k_m.gguf

Agents never import litellm or any provider SDK directly.
They call the public functions in this module only:
  - gemini_json()    — structured JSON generation (report specs)
  - claude_json()    — structured JSON critique/modification
  - ollama_json()    — local Ollama fallback
  - llamacpp_json()  — in-process llama-cpp-python (no server needed)
  - llm_json()       — auto-routes based on LLM_PROVIDER + fallback chain

All functions are async, handle retries, timeouts, and cost logging.
"""

from __future__ import annotations

import base64
import json
import logging
import re
import time
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

try:
    import litellm
    from litellm import acompletion
except ImportError:
    logger.error("The 'litellm' package is missing. Please run 'pip install litellm'.")
    litellm = None
    acompletion = None

try:
    import instructor
except ImportError:
    logger.error("The 'instructor' package is missing. Please run 'pip install instructor'.")
    instructor = None

from backend.core.config import settings
from backend.core.exceptions import LLMError, LLMResponseError, LLMTimeoutError

T = TypeVar("T", bound=Any)

# ---------------------------------------------------------------------------
# LiteLLM global config
# ---------------------------------------------------------------------------

if litellm:
    litellm.drop_params = True          # ignore unsupported params per provider
    litellm.set_verbose = False         # flip to True for request/response debug
    litellm.telemetry = False           # disable telemetry

# Corporate proxy / SSL support — reads SSL_CERT_FILE from settings if present
import os

if getattr(settings, "ssl_cert_file", None) and os.path.exists(settings.ssl_cert_file):
    os.environ["SSL_CERT_FILE"] = settings.ssl_cert_file
    os.environ["REQUESTS_CA_BUNDLE"] = settings.ssl_cert_file
else:
    # If it's set in env but invalid, unset it from environment to avoid httpx crashing
    # This handles cases where the env var is inherited from the shell but is wrong
    for env_key in ["SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"]:
        if env_key in os.environ and not os.path.exists(os.environ[env_key]):
            del os.environ[env_key]

# ---------------------------------------------------------------------------
# Model name resolution
# ---------------------------------------------------------------------------

def _gemini_model() -> str:
    """Return the LiteLLM model string for Gemini."""
    base = getattr(settings, "llm_model_gemini", "gemini-2.0-flash")
    if not base.startswith("gemini/"):
        return f"gemini/{base}"
    return base


def _claude_model() -> str:
    """Return the LiteLLM model string for Claude."""
    base = getattr(settings, "llm_model_claude", "claude-3-5-sonnet-20241022")
    # LiteLLM expects 'anthropic/' prefix for Claude
    if not base.startswith("anthropic/"):
        return f"anthropic/{base}"
    return base


def _ollama_model() -> str:
    """Return the LiteLLM model string for Ollama."""
    base = settings.local_fallback_model
    if not base.startswith("ollama/"):
        return f"ollama/{base}"
    return base

def _get_api_key(model: str) -> str | None:
    """Gets the API key for the model based on its prefix."""
    if model.startswith("gemini/"):
        return settings.google_api_key
    if model.startswith("anthropic/"):
        return settings.anthropic_api_key
    if model.startswith("gpt-") or model.startswith("openai/"):
        return settings.openai_api_key
    if model.startswith("ollama/"):
        return settings.ollama_api_key or "ollama"
    return None

# ---------------------------------------------------------------------------
# JSON extraction helper
# ---------------------------------------------------------------------------

def _safe_json_parse(text: str, provider: str = "unknown") -> dict[str, Any] | list[Any]:
    """
    Strip markdown fences and parse JSON from LLM response text.
    Handles ```json ... ``` and raw JSON responses.
    """
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        end = len(lines) - 1 if lines[-1].strip() == "```" else len(lines)
        cleaned = "\n".join(lines[1:end]).strip()
        # Remove language tag if present
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find the first JSON object/array in the text
        match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

    logger.error(f"LLM returned non-JSON from {provider}", extra={"raw_preview": text[:400]})
    raise LLMResponseError(
        detail=f"{provider} response was not valid JSON",
        safe_message="The AI returned an unexpected response format. Please try again."
    )


# ---------------------------------------------------------------------------
# Usage / cost logging
# ---------------------------------------------------------------------------

def _log_usage(response: Any, *, model: str, operation: str, duration_ms: int, report_name: str | None = None) -> None:
    """Append token usage to logs/llm_usage.jsonl."""
    try:
        usage = getattr(response, "usage", None)
        record = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "operation": operation,
            "model": model,
            "input_tokens": getattr(usage, "prompt_tokens", 0) if usage else 0,
            "output_tokens": getattr(usage, "completion_tokens", 0) if usage else 0,
            "duration_ms": duration_ms,
            "report_name": report_name
        }
        import pathlib
        log_path = pathlib.Path("logs/llm_usage.jsonl")
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        logger.info(
            f"LLM usage: {operation} ({model})",
            extra=record
        )
    except Exception as e:
        logger.warning(f"Failed to log LLM usage: {e}")


# ---------------------------------------------------------------------------
# llama-cpp-python — in-process provider (no server, no internet)
# ---------------------------------------------------------------------------
# The Llama instance is loaded once on first use and reused for all calls.
# Access is serialised via _llamacpp_lock because llama_cpp.Llama is not
# thread-safe for concurrent inference on a single model instance.

import asyncio as _asyncio
import os as _os

_llamacpp_lock = _asyncio.Lock()
_llamacpp_llm: Any = None   # llama_cpp.Llama — typed as Any to avoid hard import


def _get_llamacpp_llm() -> Any:
    """Load and cache the Llama model (lazy, first-call only)."""
    global _llamacpp_llm
    if _llamacpp_llm is not None:
        return _llamacpp_llm

    model_path = settings.llamacpp_model_path
    if not _os.path.exists(model_path):
        raise LLMError(
            detail=f"GGUF model not found at '{model_path}'",
            safe_message=(
                f"Model file not found. Run: python scripts/download_model.py "
                f"to download the default model."
            ),
        )

    try:
        from llama_cpp import Llama
    except ImportError:
        raise LLMError(
            detail="llama-cpp-python is not installed",
            safe_message="Run: pip install llama-cpp-python",
        )

    n_threads = settings.llamacpp_n_threads or (_os.cpu_count() or 4)
    logger.info(
        f"LlamaCpp: Loading model '{model_path}' "
        f"(n_ctx={settings.llamacpp_n_ctx}, threads={n_threads}, "
        f"gpu_layers={settings.llamacpp_n_gpu_layers})"
    )
    _llamacpp_llm = Llama(
        model_path=model_path,
        n_ctx=settings.llamacpp_n_ctx,
        n_threads=n_threads,
        n_gpu_layers=settings.llamacpp_n_gpu_layers,
        verbose=settings.llamacpp_verbose,
        chat_format="chatml",   # compatible with Qwen2.5, Phi-3, Mistral
    )
    logger.info("LlamaCpp: Model loaded successfully")
    return _llamacpp_llm


def _llamacpp_call_sync(
    messages: list[dict],
    response_model: type | None,
    temperature: float,
) -> Any:
    """
    Synchronous llama-cpp-python call — always run via asyncio.to_thread().

    For response_model: uses LlamaGrammar.from_json_schema() to enforce the
    Pydantic schema at token-generation level (guaranteed valid output — no
    post-hoc retries needed). Then validates with model_validate_json().

    For plain JSON: uses response_format={"type":"json_object"} (grammar-enforced).
    """
    import json as _json
    from llama_cpp import LlamaGrammar

    llm = _get_llamacpp_llm()

    if response_model is not None:
        schema = response_model.model_json_schema()
        grammar = LlamaGrammar.from_json_schema(_json.dumps(schema))
        result = llm.create_chat_completion(
            messages=messages,
            grammar=grammar,
            temperature=temperature,
        )
        content = result["choices"][0]["message"]["content"]
        return response_model.model_validate_json(content)

    result = llm.create_chat_completion(
        messages=messages,
        response_format={"type": "json_object"},
        temperature=temperature,
    )
    return result["choices"][0]["message"]["content"]


async def llamacpp_json(
    prompt: str,
    system: str | None = None,
    response_model: type[T] | None = None,
    temperature: float = 0.2,
) -> T | Any:
    """
    In-process LLM call via llama-cpp-python.

    The model is loaded once on first call and kept in memory for the lifetime
    of the process. All calls are serialised (one inference at a time).
    """
    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    t0 = time.monotonic()
    async with _llamacpp_lock:
        raw = await _asyncio.to_thread(
            _llamacpp_call_sync, messages, response_model, temperature
        )
    duration_ms = int((time.monotonic() - t0) * 1000)

    _log_usage(
        None,
        model=settings.llamacpp_model_path,
        operation="llamacpp_json",
        duration_ms=duration_ms,
    )

    if response_model is not None:
        return raw  # already a validated Pydantic instance from LlamaGrammar + model_validate_json

    # raw is a JSON string from create_chat_completion
    return _safe_json_parse(raw if isinstance(raw, str) else str(raw), "llamacpp")


# ---------------------------------------------------------------------------
# Core Unified Logic
# ---------------------------------------------------------------------------

async def llm_json(
    prompt: str,
    system: str | None = None,
    image_bytes: bytes | None = None,
    report_name: str | None = None,
    response_model: type[T] | None = None,
    provider_override: str | None = None,
    temperature: float = 0.2,
) -> T | Any:
    """
    Unified entry point for all LLM requests.
    Supports vision, structured output (Instructor), and automatic fallback.
    """
    start_ts = time.monotonic()
    model: str = ""  # resolved below; only used by litellm path

    # 1. Resolve Mode & Provider
    # If mode is "local-only", we ignore all other settings and use llamacpp if
    # available, otherwise fall back to ollama.
    if settings.llm_mode == "local-only":
        if _os.path.exists(settings.llamacpp_model_path):
            provider = "llamacpp"
            logger.debug("LLM Service: Local-only mode → llamacpp (model found)")
        else:
            provider = "ollama"
            model = _ollama_model()
            logger.debug("LLM Service: Local-only mode → ollama (no GGUF model found)")
    else:
        provider = (provider_override or settings.llm_provider).lower()
        if provider == "gemini":
            model = _gemini_model()
        elif provider == "claude":
            model = _claude_model()
        elif provider == "ollama":
            model = _ollama_model()
        elif provider == "llamacpp":
            pass  # no model string needed — uses path from settings
        else:
            model = provider  # assume it's a model name like 'gpt-4o'

    # Fast-path for llamacpp — bypasses litellm entirely
    if provider == "llamacpp":
        if image_bytes:
            raise LLMError(
                detail="llamacpp provider does not support vision inputs",
                safe_message="Switch to LLM_PROVIDER=gemini for image-based generation.",
            )
        return await llamacpp_json(
            prompt=prompt,
            system=system,
            response_model=response_model,
            temperature=temperature,
        )

    # Prepare messages
    messages = []
    if system:
        messages.append({"role": "system", "content": system})

    if image_bytes:
        # Vision request
        base64_image = base64.b64encode(image_bytes).decode("utf-8")
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64_image}"}
                }
            ]
        })
    else:
        messages.append({"role": "user", "content": prompt})

    # Prepare fallbacks
    fallbacks = []
    if settings.local_fallback_enabled and provider != "ollama":
        fallbacks.append(_ollama_model())

    # Build completion arguments
    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "api_key": _get_api_key(model),
        "timeout": settings.llm_timeout_seconds,
        "num_retries": settings.llm_max_retries,
        "fallbacks": fallbacks if fallbacks else None,
    }

    if provider == "ollama" or "ollama" in model:
        kwargs["api_base"] = settings.ollama_host

    try:
        if response_model:
            if not instructor or not litellm:
                raise LLMError(detail="Missing dependencies for structured output", safe_message="The server is missing required packages (instructor/litellm).")
            # Use Instructor for structured output
            mode = instructor.Mode.MD_JSON if "ollama" in model else instructor.Mode.TOOLS
            client = instructor.from_litellm(acompletion, mode=mode)
            response = await client.chat.completions.create(
                response_model=response_model,
                **kwargs
            )
            # Instructor returns the parsed model directly.
            duration_ms = int((time.monotonic() - start_ts) * 1000)
            # Usage logging for instructor is a bit trickier as it returns the model,
            # but we can log the duration at least.
            _log_usage(None, model=model, operation="instructor_json", duration_ms=duration_ms, report_name=report_name)
            return response
        else:
            if not acompletion:
                raise LLMError(detail="Missing litellm dependency", safe_message="The server is missing litellm package.")
            # Standard LiteLLM call with JSON mode
            if "gemini" in model:
                # Gemini often needs explicit instruction for JSON
                if isinstance(messages[-1]["content"], str):
                    messages[-1]["content"] += "\n\nRespond ONLY with valid JSON."
            else:
                kwargs["response_format"] = {"type": "json_object"}

            response = await acompletion(**kwargs)

            duration_ms = int((time.monotonic() - start_ts) * 1000)
            _log_usage(response, model=model, operation="litellm_json", duration_ms=duration_ms, report_name=report_name)

            content = response.choices[0].message.content or ""
            return _safe_json_parse(content, provider)

    except TimeoutError as err:
        raise LLMTimeoutError(detail=f"LLM request timed out after {settings.llm_timeout_seconds}s") from err
    except Exception as e:
        # If litellm is mocked or missing, AuthenticationError might not be a real type
        if litellm and hasattr(litellm, "AuthenticationError") and isinstance(litellm.AuthenticationError, type):
            if isinstance(e, litellm.AuthenticationError):
                raise LLMError(detail=f"LLM Authentication failed: {e}", safe_message="Invalid API key for LLM provider.") from e

        logger.error(f"LLM call failed: {e}", extra={"model": model, "exc": type(e).__name__}, exc_info=True)
        if isinstance(e, (LLMError, LLMResponseError, LLMTimeoutError)):
            raise
        raise LLMError(detail=f"LLM call failed: {str(e)}") from e

# ---------------------------------------------------------------------------
# Compatibility Wrappers — Used by existing agents
# ---------------------------------------------------------------------------

async def gemini_json(prompt: str, image_bytes: bytes | None = None, report_name: str | None = None) -> dict:
    return await llm_json(prompt, image_bytes=image_bytes, report_name=report_name, provider_override="gemini")

async def claude_json(system: str, user: str, report_name: str | None = None) -> dict:
    return await llm_json(user, system=system, report_name=report_name, provider_override="claude")

async def openai_json(system: str, user: str, report_name: str | None = None) -> dict:
    return await llm_json(user, system=system, report_name=report_name, provider_override="openai")

async def ollama_json(prompt: str, system: str | None = None, response_model: type[T] | None = None) -> T | Any:
    return await llm_json(prompt, system=system, response_model=response_model, provider_override="ollama")

async def openai_complete(system: str, user: str, model: str = "gpt-4o") -> str:
    response = await acompletion(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        api_key=settings.openai_api_key
    )
    return response.choices[0].message.content

async def claude_complete(system: str, user: str, model: str | None = None) -> str:
    model = model or _claude_model()
    response = await acompletion(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        api_key=settings.anthropic_api_key
    )
    return response.choices[0].message.content

async def gemini_complete(prompt: str, image_bytes: bytes | None = None) -> str:
    # Minimal text completion wrapper (returns raw text)
    model = _gemini_model()
    messages = [{"role": "user", "content": prompt}]
    if image_bytes:
        base64_image = base64.b64encode(image_bytes).decode("utf-8")
        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
            ]
        }]
    response = await acompletion(model=model, messages=messages, api_key=settings.google_api_key)
    return response.choices[0].message.content

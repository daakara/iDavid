"""
core/config.py — Application configuration.

Single source of truth for all settings. Loaded once at startup via
pydantic-settings. Never call os.getenv() anywhere else in the codebase —
import `settings` from here instead.

Usage:
    from backend.core.config import settings
    print(settings.anthropic_api_key)
"""

import shutil
from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM API Keys ─────────────────────────────────────────────────────────
    anthropic_api_key: str = Field(..., description="Anthropic Claude API key")
    google_api_key: str = Field(..., description="Google Gemini API key")
    openai_api_key: str | None = Field(default=None, description="OpenAI API key")

    # ── Power BI Service (optional) ──────────────────────────────────────────
    pbi_client_id: str = Field(default="", description="Azure AD app client ID")
    pbi_client_secret: str = Field(default="", description="Azure AD app secret")
    pbi_tenant_id: str = Field(default="", description="Azure AD tenant ID")

    # ── File paths ───────────────────────────────────────────────────────────
    root_dir: Path = Field(default=Path(__file__).parent.parent.parent)
    upload_dir: Path = Field(default=Path("uploads"))
    output_dir: Path = Field(default=Path("outputs"))
    theme_path: Path = Field(default=Path("themes/default-theme.json"))

    # ── File limits ──────────────────────────────────────────────────────────
    max_file_size_mb: int = Field(default=100, ge=1, le=500)
    max_zip_extract_mb: int = Field(
        default=200,
        ge=1,
        le=1000,
        description="Max uncompressed PBIX content size — guards against ZIP bombs",
    )

    # ── Rate limiting ────────────────────────────────────────────────────────
    rate_limit_generate: str = Field(
        default="100/minute", description="Max generate requests per client per minute"
    )
    rate_limit_critique: str = Field(
        default="100/minute", description="Max critique requests per client per minute"
    )

    # ── LLM timeouts ─────────────────────────────────────────────────────────
    llm_timeout_seconds: int = Field(default=120, ge=10, le=600)
    llm_max_retries: int = Field(default=3, ge=0, le=5)

    # ── LLM Models ───────────────────────────────────────────────────────────
    llm_model_claude: str = Field(
        default="claude-3-5-sonnet-20241022", description="Anthropic model ID"
    )
    llm_model_gemini: str = Field(
        default="gemini-2.0-flash", description="Google Gemini model ID"
    )

    # ── External Tools ───────────────────────────────────────────────────────
    pbi_tools_path: str = Field(
        default="pbi-tools", description="Path to pbi-tools executable"
    )
    ssl_cert_file: str | None = Field(
        default=None, description="Path to SSL certificate bundle for corporate proxies"
    )
    http_proxy: str | None = Field(
        default=None, description="HTTP proxy URL"
    )

    # ── App ──────────────────────────────────────────────────────────────────
    log_level: str = Field(default="INFO")
    environment: str = Field(default="development")
    llm_mode: str = Field(default="cloud", description="Global LLM mode (cloud, local-only)")
    llm_provider: str = Field(default="gemini", description="Primary LLM provider (gemini, claude, ollama)")
    allowed_origins: list[str] = Field(
        default=["http://localhost:5173"],
        description="CORS allowed origins",
    )
    mock_critique: bool = Field(default=False)
    agent_concurrency_limit: int = Field(default=2, ge=1, le=10)
    gen_fast_mode: bool = Field(
        default=False,
        description="Skip specialist review/refine pass for faster generation",
    )

    # ── Local Fallback (Ollama) ─────────────────────────────────────────────
    local_fallback_enabled: bool = Field(default=False)
    local_fallback_model: str = Field(
        default="glm-5:cloud",
        validation_alias=AliasChoices("LOCAL_FALLBACK_MODEL", "OLLAMA_MODEL", "MODEL_NAME"),
        description="Default local Ollama model name",
    )
    ollama_host: str = Field(
        default="http://localhost:11434",
        validation_alias=AliasChoices("OLLAMA_BASE_URL", "OLLAMA_HOST"),
        description="Ollama base URL",
    )
    ollama_api_key: str | None = Field(default=None, description="Ollama API key for hosted providers")

    # ── llama-cpp-python (self-contained, in-process inference) ─────────────
    llamacpp_model_path: str = Field(
        default="models/qwen2.5-3b-instruct-q4_k_m.gguf",
        description="Path to GGUF model file for llama-cpp-python provider",
    )
    llamacpp_n_ctx: int = Field(
        default=4096,
        description="Context window size (tokens). 4096 fits most generation prompts.",
    )
    llamacpp_n_threads: int = Field(
        default=0,
        description="CPU threads for inference. 0 = auto-detect from os.cpu_count().",
    )
    llamacpp_n_gpu_layers: int = Field(
        default=0,
        description="Layers to offload to GPU. 0 = CPU-only. Increase for Metal/CUDA.",
    )
    llamacpp_verbose: bool = Field(
        default=False,
        description="Show llama.cpp progress/token output. Set True to debug slow inference.",
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return upper

    @property
    def pbi_tools_available(self) -> bool:
        """Check if pbi-tools executable is found in PATH or at specified path."""
        # Case 1: Full path provided
        p = Path(self.pbi_tools_path)
        if p.exists() and p.is_file():
            return True
        # Case 2: In PATH
        return shutil.which(self.pbi_tools_path) is not None

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        lower = v.lower()
        if lower not in allowed:
            raise ValueError(f"environment must be one of {allowed}")
        return lower

    @model_validator(mode="after")
    def ensure_directories_exist(self) -> "Settings":
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        return self

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def max_zip_extract_bytes(self) -> int:
        return self.max_zip_extract_mb * 1024 * 1024

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance. Call this everywhere instead of Settings()."""
    env_path = Path(__file__).parent.parent.parent / ".env"
    print(f"DEBUG: Looking for .env at {env_path.absolute()}")
    print(f"DEBUG: .env exists: {env_path.exists()}")
    s = Settings()
    print(f"DEBUG: Loaded model_name={s.local_fallback_model}")
    print(f"DEBUG: Loaded llm_provider={s.llm_provider}")
    print(f"DEBUG: Loaded rate_limit_critique={s.rate_limit_critique}")
    return s


# Module-level singleton — import this directly
settings = get_settings()

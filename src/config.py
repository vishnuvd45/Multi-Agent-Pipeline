"""Pipeline configuration using Pydantic Settings."""

from __future__ import annotations

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # LLM
    openai_api_key: str = Field(default="", description="OpenAI API key")
    model_name: str = Field(default="gpt-4o-mini", description="LLM model name")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)

    # Failure injection
    inject_failure: bool = Field(
        default=False,
        description="When True, deliberately inject a failure into one worker for demo purposes",
    )
    failure_target_worker: str = Field(
        default="fact_checker",
        description="Which worker to inject failure into (research, analyst, fact_checker)",
    )

    # Worker configuration
    worker_timeout_seconds: float = Field(default=30.0, gt=0)
    max_retries: int = Field(default=2, ge=0, le=5)
    retry_base_delay: float = Field(default=1.0, gt=0)

    # Circuit breaker
    circuit_breaker_threshold: int = Field(
        default=2,
        ge=1,
        description="Number of worker failures before circuit breaker trips",
    )

    # API
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)

    # Logging
    log_level: str = Field(default="INFO")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()

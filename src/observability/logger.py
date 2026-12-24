"""Structured logging setup for the pipeline."""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone


class PipelineFormatter(logging.Formatter):
    """Custom formatter with color-coded levels and pipeline context."""

    COLORS = {
        "DEBUG": "\033[36m",     # Cyan
        "INFO": "\033[32m",      # Green
        "WARNING": "\033[33m",   # Yellow
        "ERROR": "\033[31m",     # Red
        "CRITICAL": "\033[35m",  # Magenta
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, self.RESET)
        timestamp = datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]
        module = record.name.split(".")[-1] if "." in record.name else record.name

        prefix = f"{color}[{timestamp}] [{record.levelname:<8}] [{module}]{self.RESET}"
        return f"{prefix} {record.getMessage()}"


def setup_logging(level: str = "INFO") -> None:
    """Configure structured logging for the entire pipeline.

    Args:
        level: Logging level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    """
    root_logger = logging.getLogger()

    # Remove existing handlers to avoid duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(PipelineFormatter())
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Suppress noisy third-party loggers
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a named logger for a pipeline component.

    Args:
        name: Logger name, typically the module or agent name.

    Returns:
        Configured Logger instance.
    """
    return logging.getLogger(f"pipeline.{name}")

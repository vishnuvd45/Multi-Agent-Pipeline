"""Retry logic with exponential backoff for worker agents."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Awaitable, Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class RetryExhausted(Exception):
    """Raised when all retry attempts have been exhausted."""

    def __init__(self, task_id: str, attempts: int, last_error: Exception):
        self.task_id = task_id
        self.attempts = attempts
        self.last_error = last_error
        super().__init__(
            f"Retry exhausted for task '{task_id}' after {attempts} attempts: {last_error}"
        )


async def retry_with_backoff(
    func: Callable[..., Awaitable[T]],
    *args: Any,
    max_retries: int = 2,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    task_id: str = "unknown",
    on_retry: Callable[[int, Exception], None] | None = None,
    **kwargs: Any,
) -> T:
    """Execute an async function with exponential backoff retry.

    Args:
        func: The async function to execute.
        *args: Positional arguments for the function.
        max_retries: Maximum number of retry attempts (0 = no retries).
        base_delay: Initial delay in seconds before first retry.
        max_delay: Maximum delay between retries in seconds.
        task_id: Identifier for logging purposes.
        on_retry: Optional callback invoked on each retry with (attempt, error).
        **kwargs: Keyword arguments for the function.

    Returns:
        The result of the function call.

    Raises:
        RetryExhausted: When all retries are used up.
    """
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            if attempt > 0:
                delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                logger.info(
                    "Retry %d/%d for task '%s' — waiting %.1fs",
                    attempt,
                    max_retries,
                    task_id,
                    delay,
                )
                await asyncio.sleep(delay)

            result = await func(*args, **kwargs)
            if attempt > 0:
                logger.info(
                    "Task '%s' succeeded on retry %d/%d",
                    task_id,
                    attempt,
                    max_retries,
                )
            return result

        except Exception as exc:
            last_error = exc
            logger.warning(
                "Task '%s' attempt %d/%d failed: %s",
                task_id,
                attempt + 1,
                max_retries + 1,
                exc,
            )
            if on_retry and attempt < max_retries:
                on_retry(attempt + 1, exc)

    assert last_error is not None
    raise RetryExhausted(task_id, max_retries + 1, last_error)


def retry_with_backoff_sync(
    func: Callable[..., T],
    *args: Any,
    max_retries: int = 2,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    task_id: str = "unknown",
    on_retry: Callable[[int, Exception], None] | None = None,
    **kwargs: Any,
) -> T:
    """Synchronous version of retry_with_backoff."""
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            if attempt > 0:
                delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                logger.info(
                    "Retry %d/%d for task '%s' — waiting %.1fs",
                    attempt,
                    max_retries,
                    task_id,
                    delay,
                )
                time.sleep(delay)

            result = func(*args, **kwargs)
            if attempt > 0:
                logger.info(
                    "Task '%s' succeeded on retry %d/%d",
                    task_id,
                    attempt,
                    max_retries,
                )
            return result

        except Exception as exc:
            last_error = exc
            logger.warning(
                "Task '%s' attempt %d/%d failed: %s",
                task_id,
                attempt + 1,
                max_retries + 1,
                exc,
            )
            if on_retry and attempt < max_retries:
                on_retry(attempt + 1, exc)

    assert last_error is not None
    raise RetryExhausted(task_id, max_retries + 1, last_error)

"""Circuit breaker pattern to abort early when too many workers fail."""

from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)


class CircuitBreakerOpen(Exception):
    """Raised when the circuit breaker is open (too many failures)."""

    def __init__(self, failure_count: int, threshold: int):
        self.failure_count = failure_count
        self.threshold = threshold
        super().__init__(
            f"Circuit breaker tripped: {failure_count} failures reached "
            f"threshold of {threshold}. Pipeline aborting to prevent cascading issues."
        )


class CircuitBreaker:
    """Monitors worker failures and trips when threshold is reached.

    Thread-safe so it can be checked from parallel worker executions.
    """

    def __init__(self, threshold: int = 2):
        self._threshold = threshold
        self._failure_count = 0
        self._is_open = False
        self._lock = threading.Lock()
        self._failed_workers: list[str] = []

    @property
    def is_open(self) -> bool:
        """Whether the circuit breaker is currently open (tripped)."""
        with self._lock:
            return self._is_open

    @property
    def failure_count(self) -> int:
        with self._lock:
            return self._failure_count

    @property
    def threshold(self) -> int:
        return self._threshold

    @property
    def failed_workers(self) -> list[str]:
        with self._lock:
            return list(self._failed_workers)

    def record_failure(self, worker_id: str) -> bool:
        """Record a worker failure. Returns True if circuit breaker trips.

        Args:
            worker_id: Identifier of the failed worker.

        Returns:
            True if this failure caused the circuit breaker to trip.
        """
        with self._lock:
            self._failure_count += 1
            self._failed_workers.append(worker_id)
            if self._failure_count >= self._threshold and not self._is_open:
                self._is_open = True
                logger.critical(
                    "Circuit breaker TRIPPED: %d failures (threshold: %d). "
                    "Failed workers: %s",
                    self._failure_count,
                    self._threshold,
                    self._failed_workers,
                )
                return True
            logger.warning(
                "Circuit breaker: %d/%d failures. Worker '%s' failed.",
                self._failure_count,
                self._threshold,
                worker_id,
            )
            return False

    def record_success(self, worker_id: str) -> None:
        """Record a worker success (no effect on open breaker)."""
        logger.debug("Circuit breaker: worker '%s' succeeded.", worker_id)

    def check(self) -> None:
        """Raise CircuitBreakerOpen if the breaker is open.

        Call this before starting a new worker to fail fast.
        """
        if self.is_open:
            raise CircuitBreakerOpen(self._failure_count, self._threshold)

    def reset(self) -> None:
        """Reset the circuit breaker to closed state."""
        with self._lock:
            self._failure_count = 0
            self._is_open = False
            self._failed_workers.clear()
        logger.info("Circuit breaker reset to CLOSED state.")

    def status_report(self) -> str:
        """Return a human-readable status string."""
        state = "OPEN (tripped)" if self.is_open else "CLOSED (healthy)"
        return (
            f"Circuit Breaker Status: {state}\n"
            f"  Failures: {self.failure_count}/{self._threshold}\n"
            f"  Failed workers: {', '.join(self.failed_workers) or 'none'}"
        )

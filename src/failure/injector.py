"""Deliberate failure injection for demonstration purposes.

When INJECT_FAILURE=true, this module injects controlled failures into
designated workers so the pipeline's failure-handling can be observed.
"""

from __future__ import annotations

import logging
import random

from src.config import Settings

logger = logging.getLogger(__name__)


class InjectedFailure(Exception):
    """An intentionally injected failure for demo/testing purposes."""

    def __init__(self, worker_type: str, reason: str):
        self.worker_type = worker_type
        self.reason = reason
        super().__init__(
            f"[INJECTED FAILURE] Worker '{worker_type}' — {reason}"
        )


class FailureInjector:
    """Injects failures into workers based on configuration.

    Usage:
        injector = FailureInjector(settings)
        injector.maybe_fail("fact_checker")  # raises if configured to fail
    """

    # Different failure scenarios for more realistic demos
    FAILURE_SCENARIOS = [
        "Simulated API timeout — external service did not respond within deadline",
        "Simulated data corruption — received malformed response payload",
        "Simulated rate limit — API quota exceeded for this billing period",
        "Simulated network error — connection reset by remote host",
        "Simulated internal error — unexpected null in required field",
    ]

    def __init__(self, settings: Settings):
        self._enabled = settings.inject_failure
        self._target_worker = settings.failure_target_worker
        self._has_fired = False

        if self._enabled:
            logger.warning(
                "Failure injection ENABLED — target worker: '%s'",
                self._target_worker,
            )

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def target_worker(self) -> str:
        return self._target_worker

    def maybe_fail(self, worker_type: str) -> None:
        """Raise InjectedFailure if this worker is the injection target.

        Args:
            worker_type: The type of the worker being executed.

        Raises:
            InjectedFailure: If failure injection is enabled and this
                worker matches the target.
        """
        if not self._enabled:
            return

        if worker_type == self._target_worker:
            scenario = random.choice(self.FAILURE_SCENARIOS)
            logger.warning(
                "INJECTING FAILURE into worker '%s': %s",
                worker_type,
                scenario,
            )
            self._has_fired = True
            raise InjectedFailure(worker_type, scenario)

    def status(self) -> str:
        """Return human-readable injector status."""
        if not self._enabled:
            return "Failure injection: DISABLED"
        fired = "has fired" if self._has_fired else "armed, not yet fired"
        return (
            f"Failure injection: ENABLED\n"
            f"  Target worker: {self._target_worker}\n"
            f"  Status: {fired}"
        )

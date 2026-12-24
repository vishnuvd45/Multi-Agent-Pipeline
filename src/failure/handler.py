"""Centralized failure handling logic for the pipeline."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from src.state import FailureRecord, WorkerResult

logger = logging.getLogger(__name__)


class FailureHandler:
    """Handles worker failures with logging and record creation."""

    @staticmethod
    def create_failure_record(
        task_id: str,
        worker_type: str,
        error: Exception,
        retry_attempt: int,
    ) -> FailureRecord:
        """Create a structured failure record from an exception."""
        record = FailureRecord(
            task_id=task_id,
            worker_type=worker_type,
            error_type=type(error).__name__,
            error_message=str(error),
            retry_attempt=retry_attempt,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        logger.error(
            "Worker failure: task=%s worker=%s error=%s attempt=%d",
            task_id,
            worker_type,
            str(error),
            retry_attempt,
        )
        return record

    @staticmethod
    def create_failed_result(
        task_id: str,
        worker_type: str,
        error: Exception,
        retry_count: int,
        execution_time: float,
    ) -> WorkerResult:
        """Create a WorkerResult that represents a terminal failure."""
        return WorkerResult(
            task_id=task_id,
            worker_type=worker_type,
            status="failed",
            content="",
            confidence=0.0,
            execution_time_seconds=execution_time,
            error_message=f"{type(error).__name__}: {error}",
            retry_count=retry_count,
        )

    @staticmethod
    def create_partial_result(
        task_id: str,
        worker_type: str,
        partial_content: str,
        execution_time: float,
        retry_count: int,
    ) -> WorkerResult:
        """Create a WorkerResult representing partial success after degradation."""
        return WorkerResult(
            task_id=task_id,
            worker_type=worker_type,
            status="partial",
            content=partial_content,
            confidence=0.3,
            execution_time_seconds=execution_time,
            error_message="Partial result after failure — some data may be incomplete",
            retry_count=retry_count,
        )

    @staticmethod
    def build_failure_report(failures: list[FailureRecord]) -> str:
        """Build a human-readable failure report from failure records."""
        if not failures:
            return "No failures occurred during pipeline execution."

        lines = ["=== Failure Report ===\n"]
        lines.append(f"Total failure events: {len(failures)}\n")

        for i, f in enumerate(failures, 1):
            status = "Resolved" if f.resolved else "Unresolved"
            lines.append(f"Failure #{i}:")
            lines.append(f"  Task: {f.task_id}")
            lines.append(f"  Worker: {f.worker_type}")
            lines.append(f"  Error: {f.error_type} — {f.error_message}")
            lines.append(f"  Retry attempt: {f.retry_attempt}")
            lines.append(f"  Time: {f.timestamp}")
            lines.append(f"  Status: {status}")
            if f.resolution:
                lines.append(f"  Resolution: {f.resolution}")
            lines.append("")

        # Summary
        resolved = sum(1 for f in failures if f.resolved)
        unresolved = len(failures) - resolved
        lines.append(f"Summary: {resolved} resolved, {unresolved} unresolved")

        return "\n".join(lines)

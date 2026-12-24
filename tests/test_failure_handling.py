"""Tests for the failure handling subsystem — the critical showcase."""

import asyncio
import time

import pytest

from src.failure.circuit_breaker import CircuitBreaker, CircuitBreakerOpen
from src.failure.handler import FailureHandler
from src.failure.injector import FailureInjector, InjectedFailure
from src.failure.retry import RetryExhausted, retry_with_backoff_sync
from src.config import Settings
from src.state import FailureRecord, WorkerResult


# ---------------------------------------------------------------------------
# Circuit Breaker Tests
# ---------------------------------------------------------------------------

class TestCircuitBreaker:
    """Test the circuit breaker pattern implementation."""

    def test_starts_closed(self):
        cb = CircuitBreaker(threshold=3)
        assert not cb.is_open
        assert cb.failure_count == 0

    def test_records_failure(self):
        cb = CircuitBreaker(threshold=3)
        cb.record_failure("worker_1")
        assert cb.failure_count == 1
        assert not cb.is_open

    def test_trips_at_threshold(self):
        cb = CircuitBreaker(threshold=2)
        cb.record_failure("worker_1")
        tripped = cb.record_failure("worker_2")
        assert tripped is True
        assert cb.is_open

    def test_does_not_trip_below_threshold(self):
        cb = CircuitBreaker(threshold=3)
        cb.record_failure("worker_1")
        tripped = cb.record_failure("worker_2")
        assert tripped is False
        assert not cb.is_open

    def test_check_raises_when_open(self):
        cb = CircuitBreaker(threshold=1)
        cb.record_failure("worker_1")
        with pytest.raises(CircuitBreakerOpen):
            cb.check()

    def test_check_passes_when_closed(self):
        cb = CircuitBreaker(threshold=3)
        cb.check()  # Should not raise

    def test_reset(self):
        cb = CircuitBreaker(threshold=1)
        cb.record_failure("worker_1")
        assert cb.is_open
        cb.reset()
        assert not cb.is_open
        assert cb.failure_count == 0

    def test_records_failed_worker_names(self):
        cb = CircuitBreaker(threshold=5)
        cb.record_failure("research")
        cb.record_failure("fact_checker")
        assert "research" in cb.failed_workers
        assert "fact_checker" in cb.failed_workers

    def test_status_report(self):
        cb = CircuitBreaker(threshold=2)
        report = cb.status_report()
        assert "CLOSED" in report
        cb.record_failure("w1")
        cb.record_failure("w2")
        report = cb.status_report()
        assert "OPEN" in report

    def test_record_success_no_effect(self):
        cb = CircuitBreaker(threshold=3)
        cb.record_success("worker_1")
        assert cb.failure_count == 0


# ---------------------------------------------------------------------------
# Retry Tests
# ---------------------------------------------------------------------------

class TestRetryWithBackoff:
    """Test the retry mechanism with exponential backoff."""

    def test_succeeds_first_try(self):
        call_count = 0

        def succeeding_func():
            nonlocal call_count
            call_count += 1
            return "success"

        result = retry_with_backoff_sync(
            succeeding_func, max_retries=2, base_delay=0.01, task_id="test"
        )
        assert result == "success"
        assert call_count == 1

    def test_succeeds_on_retry(self):
        call_count = 0

        def failing_then_succeeding():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("temporary error")
            return "recovered"

        result = retry_with_backoff_sync(
            failing_then_succeeding,
            max_retries=3,
            base_delay=0.01,
            task_id="test",
        )
        assert result == "recovered"
        assert call_count == 3

    def test_exhausts_retries(self):
        def always_fails():
            raise RuntimeError("persistent error")

        with pytest.raises(RetryExhausted) as exc_info:
            retry_with_backoff_sync(
                always_fails, max_retries=2, base_delay=0.01, task_id="test_task"
            )

        assert exc_info.value.task_id == "test_task"
        assert exc_info.value.attempts == 3

    def test_on_retry_callback(self):
        attempts = []

        def failing():
            raise ValueError("fail")

        def on_retry(attempt, error):
            attempts.append(attempt)

        with pytest.raises(RetryExhausted):
            retry_with_backoff_sync(
                failing,
                max_retries=2,
                base_delay=0.01,
                task_id="test",
                on_retry=on_retry,
            )

        assert attempts == [1, 2]

    def test_exponential_backoff_timing(self):
        """Verify that retries take progressively longer."""
        start = time.monotonic()

        def always_fails():
            raise ValueError("fail")

        with pytest.raises(RetryExhausted):
            retry_with_backoff_sync(
                always_fails,
                max_retries=2,
                base_delay=0.05,
                task_id="timing_test",
            )

        elapsed = time.monotonic() - start
        # Should have waited ~0.05 + ~0.10 = ~0.15s minimum
        assert elapsed >= 0.1


# ---------------------------------------------------------------------------
# Failure Injector Tests
# ---------------------------------------------------------------------------

class TestFailureInjector:
    """Test the failure injection mechanism."""

    def test_disabled_by_default(self):
        settings = Settings(inject_failure=False)
        injector = FailureInjector(settings)
        assert not injector.enabled
        # Should not raise
        injector.maybe_fail("any_worker")

    def test_enabled_raises_for_target(self):
        settings = Settings(
            inject_failure=True,
            failure_target_worker="fact_checker",
        )
        injector = FailureInjector(settings)
        assert injector.enabled

        with pytest.raises(InjectedFailure) as exc_info:
            injector.maybe_fail("fact_checker")

        assert exc_info.value.worker_type == "fact_checker"
        assert "INJECTED FAILURE" in str(exc_info.value)

    def test_enabled_does_not_affect_other_workers(self):
        settings = Settings(
            inject_failure=True,
            failure_target_worker="fact_checker",
        )
        injector = FailureInjector(settings)
        # Should not raise for non-target workers
        injector.maybe_fail("research")
        injector.maybe_fail("analyst")

    def test_status_report(self):
        settings = Settings(inject_failure=True, failure_target_worker="research")
        injector = FailureInjector(settings)
        status = injector.status()
        assert "ENABLED" in status
        assert "research" in status


# ---------------------------------------------------------------------------
# Failure Handler Tests
# ---------------------------------------------------------------------------

class TestFailureHandler:
    """Test the centralized failure handling logic."""

    def test_create_failure_record(self):
        record = FailureHandler.create_failure_record(
            task_id="task_1",
            worker_type="fact_checker",
            error=ValueError("test error"),
            retry_attempt=1,
        )
        assert isinstance(record, FailureRecord)
        assert record.task_id == "task_1"
        assert record.error_type == "ValueError"
        assert not record.resolved

    def test_create_failed_result(self):
        result = FailureHandler.create_failed_result(
            task_id="task_1",
            worker_type="research",
            error=TimeoutError("timed out"),
            retry_count=3,
            execution_time=10.5,
        )
        assert isinstance(result, WorkerResult)
        assert result.status == "failed"
        assert result.confidence == 0.0
        assert result.retry_count == 3

    def test_create_partial_result(self):
        result = FailureHandler.create_partial_result(
            task_id="task_1",
            worker_type="analyst",
            partial_content="Partial data here",
            execution_time=5.0,
            retry_count=1,
        )
        assert result.status == "partial"
        assert result.confidence == 0.3
        assert "Partial data" in result.content

    def test_build_failure_report_no_failures(self):
        report = FailureHandler.build_failure_report([])
        assert "No failures" in report

    def test_build_failure_report_with_failures(self):
        failures = [
            FailureRecord(
                task_id="task_1",
                worker_type="fact_checker",
                error_type="InjectedFailure",
                error_message="Simulated timeout",
                retry_attempt=1,
                timestamp="2024-01-01T00:00:00Z",
            ),
            FailureRecord(
                task_id="task_1",
                worker_type="fact_checker",
                error_type="InjectedFailure",
                error_message="Simulated timeout",
                retry_attempt=2,
                timestamp="2024-01-01T00:00:01Z",
                resolved=True,
                resolution="Succeeded on retry",
            ),
        ]
        report = FailureHandler.build_failure_report(failures)
        assert "Failure Report" in report
        assert "Total failure events: 2" in report
        assert "1 resolved" in report
        assert "1 unresolved" in report

# Failure Handling

This document describes the production-grade failure handling system built into the pipeline.

## Overview

The failure handling system has four layers, each designed to handle progressively worse scenarios:

1. **Retry with Exponential Backoff** — Transient failures recover automatically
2. **Circuit Breaker** — Cascading failures are caught early
3. **Graceful Degradation** — The pipeline continues with partial results
4. **Failure Injection** — Controlled failures for testing and demos

## Layer 1: Retry with Exponential Backoff

When a worker fails, the retry mechanism automatically re-attempts execution:

- **Base delay**: Configurable (default 1.0 seconds)
- **Backoff formula**: `delay = min(base_delay * 2^(attempt-1), max_delay)`
- **Max retries**: Configurable (default 2)
- **Callback**: Each retry triggers an `on_retry` callback that logs a `FailureRecord`

Example retry sequence with default settings:
```
Attempt 1: immediate
Attempt 2: wait 1.0s
Attempt 3: wait 2.0s
-> RetryExhausted raised
```

## Layer 2: Circuit Breaker

The circuit breaker monitors failures across all workers:

- **Threshold**: Configurable (default 2 failures)
- **Thread-safe**: Uses threading.Lock for parallel worker safety
- **States**: CLOSED (healthy) or OPEN (tripped)
- **Behavior when open**: New workers fail immediately with `CircuitBreakerOpen`

When the circuit breaker trips, it prevents further workers from wasting resources on a system that is clearly experiencing widespread issues.

## Layer 3: Graceful Degradation

When a worker ultimately fails (retries exhausted), the pipeline does not abort. Instead:

1. A `WorkerResult` with `status="failed"` is recorded
2. The failure details are logged in `FailureRecord` objects
3. The pipeline continues to the Judge with partial results
4. The Judge accounts for missing data in its scoring
5. The final output includes a detailed failure report

## Layer 4: Failure Injection

For testing and demos, the `FailureInjector` can deliberately fail a designated worker:

```bash
# Enable via environment variable
INJECT_FAILURE=true
FAILURE_TARGET_WORKER=fact_checker

# Or via CLI
python cli/main.py run "topic" --inject-failure --failure-target fact_checker
```

The injector selects from realistic failure scenarios:
- Simulated API timeout
- Simulated data corruption
- Simulated rate limit
- Simulated network error
- Simulated internal error

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `INJECT_FAILURE` | `false` | Enable failure injection |
| `FAILURE_TARGET_WORKER` | `fact_checker` | Worker to inject failure into |
| `MAX_RETRIES` | `2` | Maximum retry attempts per worker |
| `RETRY_BASE_DELAY` | `1.0` | Base delay in seconds for retries |
| `CIRCUIT_BREAKER_THRESHOLD` | `2` | Failures before circuit breaker trips |

## Demo Output

When running with `INJECT_FAILURE=true`, the logs show:

```
[WARNING] [injector] INJECTING FAILURE into worker 'fact_checker': Simulated API timeout
[WARNING] [retry]    Task 'task_3' attempt 1/3 failed: [INJECTED FAILURE] ...
[INFO]    [retry]    Retry 1/2 for task 'task_3' — waiting 1.0s
[WARNING] [retry]    Task 'task_3' attempt 2/3 failed: [INJECTED FAILURE] ...
[INFO]    [retry]    Retry 2/2 for task 'task_3' — waiting 2.0s
[WARNING] [retry]    Task 'task_3' attempt 3/3 failed: [INJECTED FAILURE] ...
[WARNING] [cb]       Circuit breaker: 1/2 failures. Worker 'task_3' failed.
[ERROR]   [handler]  Worker failure: task=task_3 worker=fact_checker ...
```

The final output includes a failure report section showing what failed, why, how many retries were attempted, and the impact on overall quality.

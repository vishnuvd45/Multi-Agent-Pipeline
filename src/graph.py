"""Main LangGraph graph construction for the multi-agent pipeline.

This module wires together the Planner, Worker, and Judge agents into
a single StateGraph with parallel fan-out, failure handling, retry logic,
circuit breaker, and an optional rework loop.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.constants import Send
from langgraph.graph import END, StateGraph

from src.agents.judge import judge_node
from src.agents.planner import planner_node
from src.config import Settings, get_settings
from src.failure.circuit_breaker import CircuitBreaker, CircuitBreakerOpen
from src.failure.handler import FailureHandler
from src.failure.injector import FailureInjector
from src.failure.retry import RetryExhausted, retry_with_backoff_sync
from src.state import (
    FailureRecord,
    PipelineOutput,
    PipelineState,
    TimelineEvent,
    WorkerResult,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level singletons set during graph build
# ---------------------------------------------------------------------------
_circuit_breaker: CircuitBreaker | None = None
_failure_injector: FailureInjector | None = None
_settings: Settings | None = None


# ---------------------------------------------------------------------------
# Worker node
# ---------------------------------------------------------------------------

@dataclass
class WorkerInput:
    """Input payload sent to a worker via the Send API."""

    task_id: str
    task_title: str
    task_description: str
    worker_type: str


def _run_worker_core(worker_input: WorkerInput, settings: Settings) -> str:
    """Execute the actual worker logic (called inside retry wrapper)."""
    # Check for injected failure BEFORE doing real work
    if _failure_injector:
        _failure_injector.maybe_fail(worker_input.worker_type)

    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=settings.model_name,
            temperature=settings.temperature,
            api_key=settings.openai_api_key,
        )

        if worker_input.worker_type == "research":
            from src.agents.workers.research import ResearchWorker

            worker = ResearchWorker(llm)
            return worker.research(worker_input.task_description)
        elif worker_input.worker_type == "analyst":
            from src.agents.workers.analyst import AnalystWorker

            worker = AnalystWorker(llm)
            return worker.analyze(worker_input.task_description)
        elif worker_input.worker_type == "fact_checker":
            from src.agents.workers.fact_checker import FactCheckerWorker

            worker = FactCheckerWorker(llm)
            return worker.fact_check(worker_input.task_description)
        else:
            raise ValueError(f"Unknown worker type: {worker_input.worker_type}")
    else:
        # Deterministic fallback — no LLM needed
        logger.info("No OpenAI API key — using deterministic worker output for %s", worker_input.worker_type)
        return (
            f"[Deterministic {worker_input.worker_type} output]\n\n"
            f"Task: {worker_input.task_title}\n"
            f"Description: {worker_input.task_description}\n\n"
            f"Key findings for '{worker_input.task_description}':\n"
            f"1. This topic requires multi-faceted analysis across technical, economic, and social dimensions.\n"
            f"2. Recent developments show significant momentum in this area with both opportunities and challenges.\n"
            f"3. Expert consensus suggests continued growth with important caveats around implementation.\n"
            f"4. Cross-domain impacts are notable, particularly in workforce transformation and policy.\n"
            f"5. Further investigation recommended for region-specific and sector-specific impacts.\n\n"
            f"Confidence: 0.75 (deterministic baseline — set OPENAI_API_KEY for LLM-powered analysis)"
        )


def worker_node(state: PipelineState, config: dict | None = None) -> dict:
    """LangGraph node for a single worker execution with retry and failure handling.

    This node is dispatched via the Send API so multiple instances run
    in parallel, one per sub-task.
    """
    settings = _settings or get_settings()
    cb = _circuit_breaker

    # Extract worker input from state (passed via Send API) or config fallback
    worker_input: WorkerInput | None = None
    if hasattr(state, '_worker_input') and state._worker_input is not None:
        worker_input = state._worker_input
    elif isinstance(state, dict) and "_worker_input" in state:
        worker_input = state["_worker_input"]
    elif config and "configurable" in config:
        worker_input = config["configurable"].get("worker_input")

    if worker_input is None:
        # This shouldn't happen in normal flow
        return {
            "worker_results": [
                WorkerResult(
                    task_id="unknown",
                    worker_type="unknown",
                    status="failed",
                    error_message="No worker input provided",
                )
            ]
        }

    task_id = worker_input.task_id
    worker_type = worker_input.worker_type
    start_time = time.monotonic()
    start_dt = datetime.now(timezone.utc)
    failures: list[FailureRecord] = []

    # Check circuit breaker before starting
    if cb and cb.is_open:
        elapsed = time.monotonic() - start_time
        return {
            "worker_results": [
                FailureHandler.create_failed_result(
                    task_id,
                    worker_type,
                    CircuitBreakerOpen(cb.failure_count, cb.threshold),
                    0,
                    elapsed,
                )
            ],
            "failures": [
                FailureRecord(
                    task_id=task_id,
                    worker_type=worker_type,
                    error_type="CircuitBreakerOpen",
                    error_message="Circuit breaker is open — skipping worker",
                    retry_attempt=0,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                )
            ],
            "circuit_broken": True,
            "circuit_breaker_message": cb.status_report(),
        }

    # Attempt execution with retries
    retry_count = 0

    def on_retry(attempt: int, error: Exception) -> None:
        nonlocal retry_count
        retry_count = attempt
        record = FailureHandler.create_failure_record(
            task_id, worker_type, error, attempt
        )
        failures.append(record)

    try:
        content = retry_with_backoff_sync(
            _run_worker_core,
            worker_input,
            settings,
            max_retries=settings.max_retries,
            base_delay=settings.retry_base_delay,
            task_id=task_id,
            on_retry=on_retry,
        )

        elapsed = time.monotonic() - start_time
        if cb:
            cb.record_success(task_id)

        # Mark earlier failures as resolved
        for f in failures:
            f.resolved = True
            f.resolution = "Succeeded on subsequent retry"

        result = WorkerResult(
            task_id=task_id,
            worker_type=worker_type,
            status="success",
            content=content,
            confidence=0.85,
            execution_time_seconds=round(elapsed, 3),
            retry_count=retry_count,
        )

        event = TimelineEvent(
            agent=f"worker:{worker_type}",
            action=f"Completed task '{worker_input.task_title}'",
            start_time=start_dt.isoformat(),
            end_time=datetime.now(timezone.utc).isoformat(),
            duration_seconds=round(elapsed, 3),
            status="completed",
            details=f"Retries: {retry_count}",
        )

        return {
            "worker_results": [result],
            "failures": failures,
            "timeline": [event],
        }

    except RetryExhausted as exc:
        elapsed = time.monotonic() - start_time

        # Record final failure
        final_failure = FailureHandler.create_failure_record(
            task_id, worker_type, exc.last_error, exc.attempts
        )
        failures.append(final_failure)

        # Check circuit breaker
        tripped = False
        if cb:
            tripped = cb.record_failure(task_id)

        # Graceful degradation: produce a partial/failed result
        result = FailureHandler.create_failed_result(
            task_id, worker_type, exc.last_error, exc.attempts, round(elapsed, 3)
        )

        event = TimelineEvent(
            agent=f"worker:{worker_type}",
            action=f"FAILED task '{worker_input.task_title}' after {exc.attempts} attempts",
            start_time=start_dt.isoformat(),
            end_time=datetime.now(timezone.utc).isoformat(),
            duration_seconds=round(elapsed, 3),
            status="failed",
            details=f"Error: {exc.last_error}",
        )

        update: dict[str, Any] = {
            "worker_results": [result],
            "failures": failures,
            "timeline": [event],
        }

        if tripped:
            update["circuit_broken"] = True
            update["circuit_breaker_message"] = cb.status_report() if cb else ""

        return update


# ---------------------------------------------------------------------------
# Fan-out / fan-in routing
# ---------------------------------------------------------------------------

def route_to_workers(state: PipelineState) -> list[Send]:
    """Route from planner to parallel workers using Send API.

    Creates one Send per sub-task, dispatching them to run in parallel.
    """
    if not state.plan:
        return []

    sends = []
    for task in state.plan.sub_tasks:
        worker_input = WorkerInput(
            task_id=task.id,
            task_title=task.title,
            task_description=task.description,
            worker_type=task.worker_type,
        )
        sends.append(
            Send(
                "worker",
                {
                    "topic": state.topic,
                    "plan": state.plan,
                    "pipeline_start_time": state.pipeline_start_time,
                    "_worker_input": worker_input,
                },
            )
        )

    logger.info("Dispatching %d workers in parallel", len(sends))
    return sends


def route_after_judge(
    state: PipelineState,
) -> Literal["synthesize", "route_to_workers"]:
    """Decide whether to accept results or request rework after judging."""
    if state.rework_requested and state.rework_count <= 1:
        logger.info("Judge requested rework — re-dispatching workers")
        return "route_to_workers"
    return "synthesize"


# ---------------------------------------------------------------------------
# Synthesis node
# ---------------------------------------------------------------------------

def synthesize_node(state: PipelineState) -> dict:
    """Synthesize the final pipeline output from all results.

    This node combines worker results, failure reports, and the judge's
    assessment into the final PipelineOutput.
    """
    from src.failure.handler import FailureHandler

    start_dt = datetime.now(timezone.utc)
    start_time = time.monotonic()

    failure_report = FailureHandler.build_failure_report(state.failures)

    # Build synthesized result text
    successful_results = [
        r for r in state.worker_results if r.status == "success"
    ]
    failed_results = [r for r in state.worker_results if r.status == "failed"]

    sections = []
    sections.append(f"Research Report: {state.topic}")
    sections.append("=" * 60)

    if state.plan:
        sections.append(f"\nPlan Summary: {state.plan.summary}\n")

    sections.append("--- Research Findings ---\n")
    for r in successful_results:
        sections.append(f"[{r.worker_type.upper()}] (Task: {r.task_id})")
        sections.append(f"Confidence: {r.confidence:.0%}")
        sections.append(r.content)
        sections.append("")

    if failed_results:
        sections.append("--- Failed Components ---\n")
        for r in failed_results:
            sections.append(
                f"[{r.worker_type.upper()}] Task {r.task_id}: FAILED"
            )
            sections.append(f"  Error: {r.error_message}")
            sections.append(
                f"  Impact: Results may be incomplete in the {r.worker_type} area."
            )
            sections.append("")

    if state.judge_assessment:
        a = state.judge_assessment
        sections.append("--- Quality Assessment ---\n")
        sections.append(f"Overall Score: {a.scores.overall}/10")
        sections.append(
            f"Completeness: {a.scores.completeness}/10 | "
            f"Accuracy: {a.scores.accuracy}/10 | "
            f"Coherence: {a.scores.coherence}/10 | "
            f"Source Quality: {a.scores.source_quality}/10"
        )
        sections.append(f"Recommendation: {a.recommendation.upper()}")
        if a.failure_impact:
            sections.append(f"Failure Impact: {a.failure_impact}")
        sections.append(f"Feedback: {a.detailed_feedback}")

    synthesized_text = "\n".join(sections)

    elapsed = time.monotonic() - start_time
    end_dt = datetime.now(timezone.utc)

    # Calculate total execution time from timeline
    total_time = sum(e.duration_seconds for e in state.timeline) + elapsed

    output = PipelineOutput(
        topic=state.topic,
        plan_summary=state.plan.summary if state.plan else "",
        synthesized_result=synthesized_text,
        worker_results=state.worker_results,
        failure_report=failure_report,
        judge_assessment=state.judge_assessment,
        timeline=state.timeline,
        total_execution_time_seconds=round(total_time, 3),
    )

    event = TimelineEvent(
        agent="synthesizer",
        action="Compiled final output",
        start_time=start_dt.isoformat(),
        end_time=end_dt.isoformat(),
        duration_seconds=round(elapsed, 3),
        status="completed",
    )

    return {
        "final_output": output,
        "current_phase": "complete",
        "timeline": [event],
    }


# ---------------------------------------------------------------------------
# Init node
# ---------------------------------------------------------------------------

def init_node(state: PipelineState) -> dict:
    """Initialize pipeline state with start time."""
    return {
        "pipeline_start_time": datetime.now(timezone.utc).isoformat(),
        "current_phase": "initialized",
    }


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_graph(
    settings: Settings | None = None,
    checkpointer: bool = True,
) -> Any:
    """Build and compile the LangGraph StateGraph.

    Args:
        settings: Pipeline settings. Uses defaults if not provided.
        checkpointer: Whether to add MemorySaver checkpointing.

    Returns:
        A compiled LangGraph that can be invoked.
    """
    global _circuit_breaker, _failure_injector, _settings

    _settings = settings or get_settings()
    _circuit_breaker = CircuitBreaker(threshold=_settings.circuit_breaker_threshold)
    _failure_injector = FailureInjector(_settings)

    graph = StateGraph(PipelineState)

    # Add nodes
    graph.add_node("init", init_node)
    graph.add_node("planner", planner_node)
    graph.add_node("worker", worker_node)
    graph.add_node("judge", judge_node)
    graph.add_node("synthesize", synthesize_node)

    # Set entry point
    graph.set_entry_point("init")

    # Edges
    graph.add_edge("init", "planner")

    # Planner fans out to parallel workers
    graph.add_conditional_edges("planner", route_to_workers, ["worker"])

    # Workers converge to judge
    graph.add_edge("worker", "judge")

    # Judge decides: accept (synthesize) or revise (rework)
    graph.add_conditional_edges(
        "judge",
        route_after_judge,
        {
            "synthesize": "synthesize",
            "route_to_workers": "planner",  # re-plan on rework
        },
    )

    # Synthesize is terminal
    graph.add_edge("synthesize", END)

    # Compile
    compile_kwargs: dict[str, Any] = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = MemorySaver()

    compiled = graph.compile(**compile_kwargs)

    logger.info("Pipeline graph compiled successfully")
    logger.info("Failure injection: %s", _failure_injector.status())
    logger.info("Circuit breaker threshold: %d", _circuit_breaker.threshold)

    return compiled


def run_pipeline(
    topic: str,
    settings: Settings | None = None,
    thread_id: str = "default",
) -> PipelineOutput:
    """Run the full pipeline on a research topic.

    This is the main entry point for executing the pipeline.

    Args:
        topic: The research topic or question.
        settings: Pipeline configuration. Uses env/defaults if not provided.
        thread_id: Thread ID for checkpointing.

    Returns:
        The final PipelineOutput with all results, failures, and assessment.
    """
    graph = build_graph(settings=settings, checkpointer=True)

    initial_state = {"topic": topic}
    config = {"configurable": {"thread_id": thread_id}}

    logger.info("Starting pipeline for topic: '%s'", topic)

    result = graph.invoke(initial_state, config=config)

    if isinstance(result, dict):
        output = result.get("final_output")
    else:
        output = getattr(result, "final_output", None)

    if output is None:
        # Build a minimal output if graph didn't produce one
        output = PipelineOutput(
            topic=topic,
            plan_summary="Pipeline did not complete normally",
            synthesized_result="Pipeline execution incomplete",
        )

    logger.info(
        "Pipeline complete. Total time: %.2fs",
        output.total_execution_time_seconds,
    )

    return output

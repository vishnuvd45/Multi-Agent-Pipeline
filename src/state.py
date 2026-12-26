"""LangGraph state schema for the multi-agent pipeline."""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Pydantic models used inside the state
# ---------------------------------------------------------------------------

class SubTask(BaseModel):
    """A single sub-task created by the Planner."""

    id: str = Field(description="Unique task identifier, e.g. 'task_1'")
    title: str = Field(description="Short title of the sub-task")
    description: str = Field(description="Detailed description of what to do")
    worker_type: Literal["research", "analyst", "fact_checker"] = Field(
        description="Which worker should handle this task"
    )
    priority: int = Field(default=1, ge=1, le=5, description="Priority 1 (highest) to 5")
    complexity: Literal["low", "medium", "high"] = Field(default="medium")


class Plan(BaseModel):
    """Structured plan output from the Planner agent."""

    topic: str = Field(description="The original research topic")
    summary: str = Field(description="High-level plan summary")
    sub_tasks: list[SubTask] = Field(description="List of sub-tasks to execute")


class WorkerResult(BaseModel):
    """Result produced by a single worker agent."""

    task_id: str
    worker_type: str
    status: Literal["success", "partial", "failed"] = "success"
    content: str = ""
    sources: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    execution_time_seconds: float = 0.0
    error_message: str | None = None
    retry_count: int = 0


class FailureRecord(BaseModel):
    """Record of a failure event."""

    task_id: str
    worker_type: str
    error_type: str
    error_message: str
    retry_attempt: int
    timestamp: str
    resolved: bool = False
    resolution: str = ""


class JudgeScore(BaseModel):
    """Quality scores from the Judge agent."""

    completeness: int = Field(ge=1, le=10)
    accuracy: int = Field(ge=1, le=10)
    coherence: int = Field(ge=1, le=10)
    source_quality: int = Field(ge=1, le=10)
    overall: int = Field(ge=1, le=10)


class JudgeAssessment(BaseModel):
    """Full assessment from the Judge agent."""

    scores: JudgeScore
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    missing_areas: list[str] = Field(default_factory=list)
    failure_impact: str = ""
    recommendation: Literal["accept", "revise", "reject"] = "accept"
    detailed_feedback: str = ""


class TimelineEvent(BaseModel):
    """A single event in the execution timeline."""

    agent: str
    action: str
    start_time: str
    end_time: str = ""
    duration_seconds: float = 0.0
    status: str = "started"
    details: str = ""


class PipelineOutput(BaseModel):
    """Final synthesized output of the pipeline."""

    topic: str
    plan_summary: str
    synthesized_result: str
    worker_results: list[WorkerResult] = Field(default_factory=list)
    failure_report: str = ""
    judge_assessment: JudgeAssessment | None = None
    timeline: list[TimelineEvent] = Field(default_factory=list)
    total_execution_time_seconds: float = 0.0


# ---------------------------------------------------------------------------
# LangGraph State
# ---------------------------------------------------------------------------

def _merge_worker_results(
    existing: list[WorkerResult], new: list[WorkerResult]
) -> list[WorkerResult]:
    """Reducer: merge worker results by appending new ones."""
    return existing + new


def _merge_failures(
    existing: list[FailureRecord], new: list[FailureRecord]
) -> list[FailureRecord]:
    """Reducer: merge failure records by appending."""
    return existing + new


def _merge_timeline(
    existing: list[TimelineEvent], new: list[TimelineEvent]
) -> list[TimelineEvent]:
    """Reducer: merge timeline events by appending."""
    return existing + new


@dataclass
class PipelineState:
    """Top-level state for the LangGraph pipeline.

    Uses Annotated reducers so that parallel worker nodes can each
    append their results without overwriting each other.
    """

    # Input
    topic: str = ""

    # Plan
    plan: Plan | None = None

    # Worker results (reducer: append)
    worker_results: Annotated[list[WorkerResult], operator.add] = field(
        default_factory=list
    )

    # Failure tracking (reducer: append)
    failures: Annotated[list[FailureRecord], operator.add] = field(
        default_factory=list
    )

    # Judge
    judge_assessment: JudgeAssessment | None = None
    rework_requested: bool = False
    rework_tasks: list[str] = field(default_factory=list)
    rework_count: int = 0

    # Timeline (reducer: append)
    timeline: Annotated[list[TimelineEvent], operator.add] = field(
        default_factory=list
    )

    # Circuit breaker
    circuit_broken: bool = False
    circuit_breaker_message: str = ""

    # Final output
    final_output: PipelineOutput | None = None

    # Internal
    pipeline_start_time: str = ""
    current_phase: str = "init"
    _worker_input: Any = None  # Passed via Send API for per-worker dispatch

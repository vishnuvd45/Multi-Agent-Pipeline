"""API request and response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.state import JudgeAssessment, PipelineOutput, WorkerResult


class PipelineRequest(BaseModel):
    """Request body for running the pipeline."""

    topic: str = Field(description="Research topic or question")
    inject_failure: bool = Field(
        default=False,
        description="Inject a deliberate failure for demo purposes",
    )
    failure_target: str = Field(
        default="fact_checker",
        description="Which worker to inject failure into",
    )
    max_retries: int = Field(default=2, ge=0, le=5)
    thread_id: str = Field(default="api-default")


class PipelineResponse(BaseModel):
    """Response body from a pipeline run."""

    topic: str
    plan_summary: str
    synthesized_result: str
    worker_results: list[WorkerResult]
    failure_report: str
    judge_assessment: JudgeAssessment | None
    total_execution_time_seconds: float


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str = "1.0.0"

"""FastAPI server exposing the multi-agent pipeline as an HTTP API."""

from __future__ import annotations

import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.api.schemas import HealthResponse, PipelineRequest, PipelineResponse
from src.config import Settings
from src.graph import run_pipeline
from src.observability.logger import setup_logging

app = FastAPI(
    title="Multi-Agent Research Pipeline",
    description=(
        "A LangGraph-based multi-agent pipeline with parallel workers, "
        "intelligent judging, and production-grade failure handling."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup() -> None:
    """Initialize logging on server startup."""
    setup_logging("INFO")


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse()


@app.post("/pipeline/run", response_model=PipelineResponse)
async def run_pipeline_endpoint(request: PipelineRequest) -> PipelineResponse:
    """Execute the multi-agent pipeline on a research topic.

    Args:
        request: Pipeline configuration and topic.

    Returns:
        Complete pipeline output including results, failures, and assessment.
    """
    try:
        settings = Settings(
            inject_failure=request.inject_failure,
            failure_target_worker=request.failure_target,
            max_retries=request.max_retries,
        )

        thread_id = request.thread_id or str(uuid.uuid4())
        output = run_pipeline(
            topic=request.topic,
            settings=settings,
            thread_id=thread_id,
        )

        return PipelineResponse(
            topic=output.topic,
            plan_summary=output.plan_summary,
            synthesized_result=output.synthesized_result,
            worker_results=output.worker_results,
            failure_report=output.failure_report,
            judge_assessment=output.judge_assessment,
            total_execution_time_seconds=output.total_execution_time_seconds,
        )

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def start_server() -> None:
    """Start the FastAPI server with uvicorn."""
    import uvicorn

    from src.config import get_settings

    settings = get_settings()
    uvicorn.run(
        "src.api.server:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
    )


if __name__ == "__main__":
    start_server()

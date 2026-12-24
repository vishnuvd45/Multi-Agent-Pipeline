"""Tests for the graph construction and state management."""

import pytest

from src.state import (
    PipelineState,
    Plan,
    SubTask,
    WorkerResult,
    FailureRecord,
    TimelineEvent,
    PipelineOutput,
    JudgeAssessment,
    JudgeScore,
)


class TestPipelineState:
    """Test the pipeline state dataclass and its reducers."""

    def test_default_state(self):
        state = PipelineState()
        assert state.topic == ""
        assert state.plan is None
        assert state.worker_results == []
        assert state.failures == []
        assert state.timeline == []
        assert not state.circuit_broken
        assert not state.rework_requested

    def test_worker_results_are_list(self):
        state = PipelineState()
        assert isinstance(state.worker_results, list)

    def test_pipeline_output_model(self):
        output = PipelineOutput(
            topic="test",
            plan_summary="test plan",
            synthesized_result="test result",
        )
        assert output.topic == "test"
        assert output.worker_results == []
        assert output.total_execution_time_seconds == 0.0


class TestPlan:
    """Test the Plan model."""

    def test_plan_creation(self):
        plan = Plan(
            topic="AI",
            summary="Research AI",
            sub_tasks=[
                SubTask(
                    id="t1",
                    title="Research",
                    description="Do research",
                    worker_type="research",
                ),
            ],
        )
        assert len(plan.sub_tasks) == 1
        assert plan.topic == "AI"


class TestWorkerResult:
    """Test the WorkerResult model."""

    def test_success_result(self):
        result = WorkerResult(
            task_id="t1",
            worker_type="research",
            status="success",
            content="Findings here",
            confidence=0.9,
        )
        assert result.status == "success"
        assert result.error_message is None

    def test_failed_result(self):
        result = WorkerResult(
            task_id="t1",
            worker_type="fact_checker",
            status="failed",
            error_message="Timeout",
            confidence=0.0,
        )
        assert result.status == "failed"
        assert result.confidence == 0.0

    def test_confidence_range_validation(self):
        with pytest.raises(ValueError):
            WorkerResult(
                task_id="t1",
                worker_type="research",
                confidence=1.5,
            )


class TestTimelineEvent:
    """Test the TimelineEvent model."""

    def test_event_creation(self):
        event = TimelineEvent(
            agent="planner",
            action="Created plan",
            start_time="2024-01-01T00:00:00Z",
            end_time="2024-01-01T00:00:05Z",
            duration_seconds=5.0,
            status="completed",
        )
        assert event.agent == "planner"
        assert event.duration_seconds == 5.0

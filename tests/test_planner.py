"""Tests for the Planner agent."""

import pytest

from src.agents.planner import PlannerAgent
from src.state import Plan, SubTask


class TestPlannerFallback:
    """Test the fallback plan generation (no LLM needed)."""

    def test_fallback_plan_has_three_tasks(self):
        plan = PlannerAgent._fallback_plan("climate change")
        assert isinstance(plan, Plan)
        assert len(plan.sub_tasks) == 3

    def test_fallback_plan_covers_all_worker_types(self):
        plan = PlannerAgent._fallback_plan("AI ethics")
        worker_types = {t.worker_type for t in plan.sub_tasks}
        assert worker_types == {"research", "analyst", "fact_checker"}

    def test_fallback_plan_includes_topic(self):
        topic = "quantum computing"
        plan = PlannerAgent._fallback_plan(topic)
        assert plan.topic == topic
        assert topic in plan.summary

    def test_fallback_plan_task_ids_are_unique(self):
        plan = PlannerAgent._fallback_plan("test topic")
        ids = [t.id for t in plan.sub_tasks]
        assert len(ids) == len(set(ids))

    def test_fallback_plan_priorities_are_valid(self):
        plan = PlannerAgent._fallback_plan("test topic")
        for task in plan.sub_tasks:
            assert 1 <= task.priority <= 5

    def test_fallback_plan_complexity_is_valid(self):
        plan = PlannerAgent._fallback_plan("test topic")
        for task in plan.sub_tasks:
            assert task.complexity in ("low", "medium", "high")


class TestSubTaskModel:
    """Test SubTask Pydantic model validation."""

    def test_valid_subtask(self):
        task = SubTask(
            id="task_1",
            title="Research AI",
            description="Research AI developments",
            worker_type="research",
            priority=1,
            complexity="medium",
        )
        assert task.id == "task_1"

    def test_invalid_worker_type_raises(self):
        with pytest.raises(ValueError):
            SubTask(
                id="task_1",
                title="Test",
                description="Test",
                worker_type="invalid_type",
                priority=1,
                complexity="medium",
            )

    def test_priority_out_of_range_raises(self):
        with pytest.raises(ValueError):
            SubTask(
                id="task_1",
                title="Test",
                description="Test",
                worker_type="research",
                priority=0,
                complexity="medium",
            )

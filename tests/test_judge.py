"""Tests for the Judge agent (fallback logic, no LLM needed)."""

import pytest

from src.agents.judge import JudgeAgent
from src.state import JudgeAssessment, JudgeScore, WorkerResult


class TestJudgeFallback:
    """Test the fallback assessment generation."""

    def test_fallback_all_success(self):
        results = [
            WorkerResult(task_id="t1", worker_type="research", status="success", content="data"),
            WorkerResult(task_id="t2", worker_type="analyst", status="success", content="data"),
            WorkerResult(task_id="t3", worker_type="fact_checker", status="success", content="data"),
        ]
        assessment = JudgeAgent._fallback_assessment(results, "No failures")
        assert assessment.scores.completeness == 10
        assert assessment.recommendation == "accept"
        assert len(assessment.missing_areas) == 0

    def test_fallback_one_failure(self):
        results = [
            WorkerResult(task_id="t1", worker_type="research", status="success", content="data"),
            WorkerResult(task_id="t2", worker_type="analyst", status="success", content="data"),
            WorkerResult(task_id="t3", worker_type="fact_checker", status="failed", error_message="timeout"),
        ]
        assessment = JudgeAgent._fallback_assessment(results, "1 failure")
        assert assessment.scores.completeness < 10
        assert len(assessment.missing_areas) == 1
        assert "fact_checker" in assessment.missing_areas[0]

    def test_fallback_all_failures(self):
        results = [
            WorkerResult(task_id="t1", worker_type="research", status="failed", error_message="err"),
            WorkerResult(task_id="t2", worker_type="analyst", status="failed", error_message="err"),
            WorkerResult(task_id="t3", worker_type="fact_checker", status="failed", error_message="err"),
        ]
        assessment = JudgeAgent._fallback_assessment(results, "all failed")
        assert assessment.scores.overall <= 3
        assert assessment.recommendation == "revise"

    def test_fallback_scores_are_in_range(self):
        results = [
            WorkerResult(task_id="t1", worker_type="research", status="success", content="data"),
        ]
        assessment = JudgeAgent._fallback_assessment(results, "")
        for field in ["completeness", "accuracy", "coherence", "source_quality", "overall"]:
            score = getattr(assessment.scores, field)
            assert 1 <= score <= 10, f"{field} score {score} out of range"


class TestJudgeAssessmentModel:
    """Test JudgeAssessment Pydantic model."""

    def test_valid_assessment(self):
        assessment = JudgeAssessment(
            scores=JudgeScore(
                completeness=8,
                accuracy=7,
                coherence=9,
                source_quality=6,
                overall=7,
            ),
            strengths=["Good coverage"],
            weaknesses=["Missing sources"],
            recommendation="accept",
            detailed_feedback="Good work overall.",
        )
        assert assessment.recommendation == "accept"

    def test_invalid_score_raises(self):
        with pytest.raises(ValueError):
            JudgeScore(
                completeness=11,
                accuracy=7,
                coherence=9,
                source_quality=6,
                overall=7,
            )

    def test_invalid_recommendation_raises(self):
        with pytest.raises(ValueError):
            JudgeAssessment(
                scores=JudgeScore(
                    completeness=8, accuracy=7, coherence=9,
                    source_quality=6, overall=7,
                ),
                recommendation="maybe",
            )

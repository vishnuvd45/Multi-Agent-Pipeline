"""Tests for worker tools (no LLM needed)."""

import pytest

from src.tools.search import web_search, get_source_details
from src.tools.analysis import compare_perspectives, analyze_trends, identify_key_stakeholders
from src.tools.validation import verify_claim, check_source_consistency, detect_bias


class TestSearchTools:
    """Test the simulated search tools."""

    def test_web_search_known_topic(self):
        result = web_search.invoke({"query": "artificial intelligence"})
        assert "artificial intelligence" in result.lower()
        assert "Search results" in result

    def test_web_search_unknown_topic(self):
        result = web_search.invoke({"query": "obscure topic xyz"})
        assert "Search results" in result
        assert len(result) > 0

    def test_get_source_details_known(self):
        result = get_source_details.invoke({"source_name": "MIT Technology Review"})
        assert "High reliability" in result

    def test_get_source_details_unknown(self):
        result = get_source_details.invoke({"source_name": "Unknown Blog"})
        assert "moderate reliability" in result.lower()


class TestAnalysisTools:
    """Test the analysis tools."""

    def test_compare_perspectives(self):
        result = compare_perspectives.invoke({
            "topic": "AI ethics",
            "perspectives": "industry, academia, government",
        })
        assert "Comparative Analysis" in result
        assert "industry" in result

    def test_analyze_trends(self):
        result = analyze_trends.invoke({"topic": "AI", "timeframe": "10 years"})
        assert "Trend Analysis" in result
        assert "10 years" in result

    def test_identify_key_stakeholders(self):
        result = identify_key_stakeholders.invoke({"topic": "climate policy"})
        assert "Stakeholder Analysis" in result
        assert "Primary Stakeholders" in result


class TestValidationTools:
    """Test the fact validation tools."""

    def test_verify_claim(self):
        result = verify_claim.invoke({"claim": "AI is transforming healthcare"})
        assert "Fact Check Result" in result
        assert "Verdict" in result

    def test_check_source_consistency(self):
        result = check_source_consistency.invoke({
            "sources": "Nature, Science, MIT Technology Review"
        })
        assert "Source Consistency Check" in result
        assert "3" in result

    def test_detect_bias(self):
        result = detect_bias.invoke({
            "text": "This is a sample text for bias detection analysis purposes."
        })
        assert "Bias Analysis Report" in result

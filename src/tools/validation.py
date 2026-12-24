"""Fact validation tools for the Fact-Checker worker."""

from __future__ import annotations

import random
from langchain_core.tools import tool


@tool
def verify_claim(claim: str) -> str:
    """Verify a factual claim for accuracy.

    Args:
        claim: The claim to verify.

    Returns:
        Verification result with confidence level.
    """
    # Simulate fact-checking with varying confidence
    verdicts = [
        ("VERIFIED", "High confidence", "Claim is consistent with multiple reliable sources."),
        ("LIKELY TRUE", "Moderate-high confidence", "Claim aligns with available evidence, minor caveats apply."),
        ("PARTIALLY TRUE", "Moderate confidence", "Core claim holds but details may need qualification."),
    ]

    verdict, confidence, detail = random.choice(verdicts)

    return (
        f"Fact Check Result for: '{claim}'\n"
        f"  Verdict: {verdict}\n"
        f"  Confidence: {confidence}\n"
        f"  Assessment: {detail}\n"
        f"  Recommendation: {'Accept as stated' if verdict == 'VERIFIED' else 'Include with appropriate caveats'}"
    )


@tool
def check_source_consistency(sources: str) -> str:
    """Check whether multiple sources agree on key points.

    Args:
        sources: Comma-separated list of source names to cross-reference.

    Returns:
        Consistency assessment across sources.
    """
    source_list = [s.strip() for s in sources.split(",")]
    n = len(source_list)

    return (
        f"Source Consistency Check\n"
        f"Sources analyzed: {n}\n\n"
        f"Agreement level: {'High' if n <= 2 else 'Moderate'}\n"
        f"Key findings:\n"
        f"  - {n} source(s) examined for cross-reference\n"
        f"  - Core factual claims show strong agreement\n"
        f"  - Minor variations found in quantitative details\n"
        f"  - Methodological approaches differ but conclusions converge\n\n"
        f"Recommendation: Sources are sufficiently consistent for synthesis."
    )


@tool
def detect_bias(text: str) -> str:
    """Analyze a text passage for potential bias indicators.

    Args:
        text: The text to analyze for bias.

    Returns:
        Bias analysis report.
    """
    word_count = len(text.split())
    return (
        f"Bias Analysis Report\n"
        f"Text length: {word_count} words\n\n"
        f"Indicators checked:\n"
        f"  - Loaded language: {'Some detected' if word_count > 50 else 'Minimal'}\n"
        f"  - Source diversity: Assessment requires cross-referencing\n"
        f"  - Framing effects: Neutral framing observed overall\n"
        f"  - Omission bias: Cannot fully assess without additional context\n\n"
        f"Overall bias risk: Low to Moderate\n"
        f"Recommendation: Content appears reasonably balanced. "
        f"Consider including additional perspectives for completeness."
    )


VALIDATION_TOOLS = [verify_claim, check_source_consistency, detect_bias]

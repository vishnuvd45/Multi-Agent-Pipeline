"""Analysis tools for the Analyst worker."""

from __future__ import annotations

from langchain_core.tools import tool


@tool
def compare_perspectives(topic: str, perspectives: str) -> str:
    """Compare multiple perspectives or viewpoints on a topic.

    Args:
        topic: The topic being analyzed.
        perspectives: Comma-separated list of perspectives to compare.

    Returns:
        A structured comparison analysis.
    """
    perspective_list = [p.strip() for p in perspectives.split(",")]
    lines = [f"Comparative Analysis: {topic}\n"]
    lines.append(f"Perspectives analyzed: {len(perspective_list)}\n")

    for i, p in enumerate(perspective_list, 1):
        lines.append(f"Perspective {i}: {p}")
        lines.append(f"  - Key argument: {p} presents a distinct viewpoint on {topic}")
        lines.append(
            f"  - Strength: Offers unique insights from the {p} standpoint"
        )
        lines.append(
            f"  - Limitation: May not fully account for opposing viewpoints"
        )
        lines.append("")

    lines.append("Cross-cutting themes:")
    lines.append(f"  - All perspectives acknowledge the significance of {topic}")
    lines.append(
        "  - Disagreements center on approach, timeline, and resource allocation"
    )
    lines.append(
        "  - Common ground exists in recognizing the need for evidence-based policy"
    )

    return "\n".join(lines)


@tool
def analyze_trends(topic: str, timeframe: str = "5 years") -> str:
    """Analyze trends and patterns related to a topic over a timeframe.

    Args:
        topic: The topic to analyze trends for.
        timeframe: The timeframe for trend analysis (e.g., '5 years').

    Returns:
        Trend analysis report.
    """
    return (
        f"Trend Analysis: {topic} (over {timeframe})\n\n"
        f"1. Growth Trajectory\n"
        f"   - Interest in {topic} has shown consistent upward trend\n"
        f"   - Acceleration observed in the most recent 2-year period\n"
        f"   - Key inflection points correlate with major policy or technology shifts\n\n"
        f"2. Sectoral Impact\n"
        f"   - Technology sector: High impact, rapid adoption\n"
        f"   - Policy/Government: Moderate impact, increasing regulation\n"
        f"   - Public discourse: Growing awareness and engagement\n\n"
        f"3. Projected Outlook\n"
        f"   - Continued growth expected over the next {timeframe}\n"
        f"   - Key uncertainties: regulatory environment, technological breakthroughs\n"
        f"   - Potential disruption factors identified in adjacent domains\n"
    )


@tool
def identify_key_stakeholders(topic: str) -> str:
    """Identify key stakeholders and their positions on a topic.

    Args:
        topic: The topic to analyze stakeholders for.

    Returns:
        Stakeholder analysis.
    """
    return (
        f"Stakeholder Analysis: {topic}\n\n"
        f"1. Primary Stakeholders\n"
        f"   - Researchers and academics: Drive fundamental understanding\n"
        f"   - Policymakers: Shape regulatory frameworks\n"
        f"   - Industry leaders: Determine commercial applications\n\n"
        f"2. Secondary Stakeholders\n"
        f"   - General public: End beneficiaries and affected parties\n"
        f"   - Media: Shape public narrative and awareness\n"
        f"   - NGOs and advocacy groups: Provide oversight and advocacy\n\n"
        f"3. Emerging Stakeholders\n"
        f"   - International bodies: Coordinate cross-border responses\n"
        f"   - Startups and innovators: Disrupt established approaches\n"
    )


ANALYSIS_TOOLS = [compare_perspectives, analyze_trends, identify_key_stakeholders]

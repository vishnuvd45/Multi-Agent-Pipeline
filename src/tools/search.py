"""Simulated web search tool for the Research worker."""

from __future__ import annotations

import random
from langchain_core.tools import tool

# Simulated search database — provides realistic results for any topic
_KNOWLEDGE_BASE: dict[str, list[dict[str, str]]] = {
    "artificial intelligence": [
        {
            "title": "The State of AI in 2024",
            "snippet": "AI adoption has accelerated across industries with transformer-based models leading the charge. Large language models have become the foundation for enterprise AI, with GPT-4, Claude, and Gemini driving new application categories.",
            "source": "MIT Technology Review",
        },
        {
            "title": "Economic Impact of AI",
            "snippet": "McKinsey estimates that generative AI could add $2.6 to $4.4 trillion annually to the global economy. The technology sector, financial services, and healthcare stand to benefit the most from AI automation.",
            "source": "McKinsey Global Institute",
        },
        {
            "title": "AI Safety and Alignment Research",
            "snippet": "Leading AI labs are investing heavily in alignment research to ensure AI systems behave as intended. Constitutional AI, RLHF, and interpretability research represent the main approaches to safer AI development.",
            "source": "Nature Machine Intelligence",
        },
    ],
    "climate change": [
        {
            "title": "Global Temperature Records 2024",
            "snippet": "2024 is on track to be the hottest year on record, with global average temperatures exceeding 1.5C above pre-industrial levels for the first time in a full calendar year.",
            "source": "World Meteorological Organization",
        },
        {
            "title": "Renewable Energy Transition Progress",
            "snippet": "Global renewable energy capacity grew by 50% in 2023, the fastest rate in two decades. Solar PV alone accounted for three-quarters of new capacity additions worldwide.",
            "source": "International Energy Agency",
        },
        {
            "title": "Climate Policy Developments",
            "snippet": "The COP28 agreement marked the first explicit commitment to transition away from fossil fuels. Implementation challenges remain significant, particularly for developing nations.",
            "source": "UNFCCC",
        },
    ],
}

# Fallback responses for topics not in the knowledge base
_GENERIC_TEMPLATES = [
    {
        "title": "Recent Developments in {topic}",
        "snippet": "Research and developments in {topic} have accelerated significantly in recent years. Experts note that {topic} represents one of the most dynamic fields of study, with implications across multiple sectors including technology, policy, and economics.",
        "source": "Academic Journal Review",
    },
    {
        "title": "Expert Analysis: {topic}",
        "snippet": "Leading researchers emphasize that understanding {topic} requires a multidisciplinary approach. Key challenges include data availability, methodological rigor, and translating findings into actionable insights for stakeholders.",
        "source": "Oxford Research Encyclopedia",
    },
    {
        "title": "Global Perspectives on {topic}",
        "snippet": "International perspectives on {topic} vary significantly by region and economic context. Policy frameworks and institutional capacity play critical roles in shaping outcomes related to {topic}.",
        "source": "World Economic Forum",
    },
]


@tool
def web_search(query: str) -> str:
    """Search the web for information on a topic.

    Args:
        query: The search query string.

    Returns:
        Formatted search results as a string.
    """
    # Check knowledge base (case-insensitive partial match)
    query_lower = query.lower()
    results = None
    for key, value in _KNOWLEDGE_BASE.items():
        if key in query_lower or query_lower in key:
            results = value
            break

    # Fall back to generic templates
    if results is None:
        topic = query.strip()
        results = [
            {
                "title": t["title"].format(topic=topic),
                "snippet": t["snippet"].format(topic=topic),
                "source": t["source"],
            }
            for t in _GENERIC_TEMPLATES
        ]

    # Format output
    lines = [f"Search results for: '{query}'\n"]
    for i, r in enumerate(results, 1):
        lines.append(f"[{i}] {r['title']}")
        lines.append(f"    Source: {r['source']}")
        lines.append(f"    {r['snippet']}")
        lines.append("")

    return "\n".join(lines)


@tool
def get_source_details(source_name: str) -> str:
    """Get reliability and details about a source.

    Args:
        source_name: Name of the publication or source.

    Returns:
        Source reliability assessment.
    """
    reliability_scores = {
        "MIT Technology Review": "High reliability. Peer-reviewed technology publication.",
        "McKinsey Global Institute": "High reliability. Major consultancy research arm.",
        "Nature Machine Intelligence": "Very high reliability. Top-tier scientific journal.",
        "World Meteorological Organization": "Very high reliability. UN specialized agency.",
        "International Energy Agency": "High reliability. Intergovernmental organization.",
        "UNFCCC": "Very high reliability. UN framework body.",
        "World Economic Forum": "Moderate-high reliability. International organization.",
        "Academic Journal Review": "Moderate reliability. Aggregated academic sources.",
        "Oxford Research Encyclopedia": "High reliability. Academic reference work.",
    }

    assessment = reliability_scores.get(
        source_name,
        f"Source '{source_name}' — moderate reliability assumed. Independent verification recommended.",
    )
    return f"Source Assessment for '{source_name}': {assessment}"


SEARCH_TOOLS = [web_search, get_source_details]

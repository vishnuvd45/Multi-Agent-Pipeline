"""Graph visualization using Mermaid diagram generation."""

from __future__ import annotations


def generate_mermaid_diagram() -> str:
    """Generate a Mermaid diagram representing the pipeline graph.

    Returns:
        A Mermaid diagram string that can be rendered in Markdown.
    """
    return """```mermaid
graph TD
    START([Start]) --> PLAN[Planner Agent]
    PLAN -->|Creates sub-tasks| FAN{Fan Out}

    FAN -->|Sub-task 1| W1[Research Worker]
    FAN -->|Sub-task 2| W2[Analysis Worker]
    FAN -->|Sub-task 3| W3[Fact-Check Worker]

    W1 -->|Success| COLLECT[Collect Results]
    W2 -->|Success| COLLECT
    W3 -->|Success| COLLECT

    W1 -->|Failure| R1{Retry?}
    W2 -->|Failure| R2{Retry?}
    W3 -->|Failure| R3{Retry?}

    R1 -->|Yes, attempt N| W1
    R2 -->|Yes, attempt N| W2
    R3 -->|Yes, attempt N| W3

    R1 -->|Exhausted| CB{Circuit Breaker}
    R2 -->|Exhausted| CB
    R3 -->|Exhausted| CB

    CB -->|Threshold reached| ABORT([Abort with Report])
    CB -->|Under threshold| DEGRADE[Graceful Degradation]

    DEGRADE -->|Partial result| COLLECT

    COLLECT --> JUDGE[Judge Agent]

    JUDGE -->|Accept| SYNTHESIZE[Synthesize Output]
    JUDGE -->|Revise| REWORK{Rework?}

    REWORK -->|Attempt <= 1| FAN
    REWORK -->|Max reworks reached| SYNTHESIZE

    SYNTHESIZE --> OUTPUT([Final Output])

    style PLAN fill:#4A90D9,stroke:#2C5F8A,color:#fff
    style W1 fill:#50C878,stroke:#2E8B57,color:#fff
    style W2 fill:#50C878,stroke:#2E8B57,color:#fff
    style W3 fill:#50C878,stroke:#2E8B57,color:#fff
    style JUDGE fill:#9B59B6,stroke:#7D3C98,color:#fff
    style CB fill:#E74C3C,stroke:#C0392B,color:#fff
    style ABORT fill:#E74C3C,stroke:#C0392B,color:#fff
    style DEGRADE fill:#F39C12,stroke:#D68910,color:#fff
    style REWORK fill:#F39C12,stroke:#D68910,color:#fff
```"""


def generate_state_diagram() -> str:
    """Generate a Mermaid state diagram showing pipeline phases.

    Returns:
        A Mermaid state diagram string.
    """
    return """```mermaid
stateDiagram-v2
    [*] --> Planning
    Planning --> Executing: Plan created
    Executing --> Collecting: All workers done
    Executing --> Retrying: Worker failed
    Retrying --> Executing: Retry attempt
    Retrying --> Degraded: Retries exhausted
    Retrying --> Aborted: Circuit breaker tripped
    Degraded --> Collecting: Partial results
    Collecting --> Judging: Results collected
    Judging --> Synthesizing: Accepted
    Judging --> Executing: Rework requested
    Synthesizing --> [*]: Output ready
    Aborted --> [*]: Error report
```"""


def print_ascii_graph() -> str:
    """Return a simple ASCII representation of the pipeline graph.

    Returns:
        ASCII art showing the pipeline flow.
    """
    return """
    +-----------+
    |   START   |
    +-----+-----+
          |
    +-----v-----+
    |  PLANNER  | Decomposes topic into sub-tasks
    +-----+-----+
          |
     +----+----+
     |  FAN OUT |  (parallel dispatch via Send API)
     +--+--+--+-+
        |  |  |
   +----+  |  +----+
   |       |       |
+--v--+ +--v--+ +--v--+
|RSRCH| |ANLYS| |FCHCK|  Worker Agents (parallel)
+--+--+ +--+--+ +--+--+
   |       |       |
   | +-----+       |
   | | On failure:  |
   | | Retry (exp. backoff)
   | | Circuit breaker check
   | | Graceful degradation
   | +-----+       |
   |       |       |
+--v-------v-------v--+
|    COLLECT RESULTS   |
+----------+-----------+
           |
    +------v------+
    |    JUDGE    |  Scores quality, can request rework
    +------+------+
           |
    +------v------+
    |  SYNTHESIZE |  Final output with failure report
    +------+------+
           |
    +------v------+
    |    OUTPUT   |
    +-------------+
"""

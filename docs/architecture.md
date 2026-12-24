# Architecture

## Overview

The Multi-Agent Pipeline is built on LangGraph's StateGraph and uses the Send API for parallel worker dispatch. The system follows a Plan-Execute-Judge pattern with production-grade failure handling.

## Components

### 1. Planner Agent
- Receives a research topic
- Decomposes it into 3-5 sub-tasks using an LLM
- Outputs a structured `Plan` (Pydantic model) with sub-tasks assigned to worker types
- Falls back to a deterministic plan if LLM output cannot be parsed

### 2. Worker Agents (Parallel)
Three specialized workers, each with their own tools:

| Worker | Tools | Purpose |
|--------|-------|---------|
| Research | `web_search`, `get_source_details` | Information gathering and synthesis |
| Analyst | `compare_perspectives`, `analyze_trends`, `identify_key_stakeholders` | Comparative analysis and trend identification |
| Fact-Checker | `verify_claim`, `check_source_consistency`, `detect_bias` | Claim validation and bias detection |

Workers are dispatched in parallel using LangGraph's `Send` API. Each worker node includes retry logic and reports structured `WorkerResult` objects.

### 3. Failure Handling Layer
See [failure_handling.md](failure_handling.md) for details.

### 4. Judge Agent
- Receives all worker outputs (including failures)
- Scores on five dimensions: completeness, accuracy, coherence, source quality, overall
- Can request one rework cycle if quality is insufficient
- Produces a `JudgeAssessment` with recommendation (accept/revise/reject)

### 5. Synthesizer
- Combines all results into a final `PipelineOutput`
- Includes the failure report and judge assessment
- Calculates total execution time from timeline events

## State Management

The pipeline uses a `PipelineState` dataclass with annotated reducers:

```python
@dataclass
class PipelineState:
    topic: str
    plan: Plan | None
    worker_results: Annotated[list[WorkerResult], operator.add]  # append reducer
    failures: Annotated[list[FailureRecord], operator.add]        # append reducer
    timeline: Annotated[list[TimelineEvent], operator.add]        # append reducer
    judge_assessment: JudgeAssessment | None
    # ...
```

The `operator.add` reducers allow parallel worker nodes to each append their results without overwriting each other.

## Graph Flow

```
START -> init -> planner -> [worker, worker, worker] -> judge -> synthesize -> END
                                                          |
                                                          v (if revise)
                                                        planner (rework loop, max 1)
```

Checkpointing is handled by LangGraph's `MemorySaver`.

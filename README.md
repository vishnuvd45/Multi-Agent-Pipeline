# Multi-Agent Research Pipeline

**Production-grade multi-agent orchestration with LangGraph — parallel execution, intelligent quality judging, and comprehensive failure handling.**

![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=flat-square&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-1c3c3c?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

A multi-agent system that takes a research topic, decomposes it into parallel sub-tasks using a **Planner** agent, executes them concurrently with specialized **Worker** agents via LangGraph's `Send` API, and produces a quality-assessed research output scored by a **Judge** agent — even when things go wrong.

---

## Pipeline Architecture

<p align="center">
  <img src="images/pipeline_flow.png" alt="Pipeline Flow Diagram" width="800"/>
</p>

The pipeline follows a **Plan → Execute → Evaluate** pattern:

1. **Planner** decomposes the topic into typed sub-tasks (`research`, `analyst`, `fact_checker`)
2. **Workers** execute in parallel via LangGraph's `Send` API — true concurrent fan-out, not sequential
3. **Judge** evaluates all results on completeness, accuracy, consistency, and depth
4. If quality is below threshold, the Judge can trigger a **rework loop** back to the workers

---

## Key Features

- **Parallel Agent Execution** — Workers run concurrently using LangGraph's `Send` API, not sequential chains
- **Typed Worker Specialization** — Research, analyst, and fact-checker agents with distinct behaviors
- **Quality Scoring** — Judge agent scores on 4 dimensions with ACCEPT / REWORK / REJECT decisions
- **Failure Injection** — Built-in failure simulator for testing resilience (`--inject-failure`)
- **Retry with Exponential Backoff** — Configurable retry attempts with increasing delays
- **Circuit Breaker** — Prevents cascading failures by halting retries after repeated failures
- **Graceful Degradation** — Pipeline produces partial results when workers fail instead of crashing
- **Deterministic Fallback** — Runs fully without an API key using deterministic agent logic
- **Structured Observability** — Timeline tracking, structured logging, and execution visualization
- **Multiple Interfaces** — CLI (Typer), Streamlit dashboard, FastAPI server

---

## Screenshots

### Successful Pipeline Run
<p align="center">
  <img src="images/pipeline_run.png" alt="Pipeline Run" width="750"/>
</p>

Planner decomposes the topic into 3 sub-tasks → Workers execute in parallel → Judge scores 10/10 and accepts.

### Failure Handling in Action
<p align="center">
  <img src="images/failure_handling.png" alt="Failure Handling" width="750"/>
</p>

Worker 2 fails → retries 3 times with exponential backoff → circuit breaker opens → graceful degradation kicks in → Judge accepts with caveats.

### Generated Research Report
<p align="center">
  <img src="images/pipeline_report.png" alt="Research Report" width="750"/>
</p>

Final scored report with sections from each worker, source citations, and confidence scores.

---

## Quick Start

### Installation

```bash
git clone https://github.com/vishnuvd45/Multi-Agent-Pipeline.git
cd Multi-Agent-Pipeline
pip install -r requirements.txt
```

### Run the Pipeline

```bash
# Basic research (deterministic mode — no API key needed)
python -m cli.main run "Advances in Quantum Computing"

# With failure injection to see resilience patterns
python -m cli.main run --inject-failure "AI Safety Research"

# With verbose logging
python -m cli.main run "Climate change mitigation strategies" --verbose

# With OpenAI for LLM-powered agents (optional)
export OPENAI_API_KEY=your-key
python -m cli.main run "Your Research Topic"
```

### Web UI

```bash
streamlit run ui/app.py
```

### API Server

```bash
python -m src.api.server
# POST http://localhost:8000/pipeline/run with {"topic": "..."}
```

---

## Failure Handling Patterns

The pipeline implements four layers of fault tolerance:

| Pattern | What It Does | When It Triggers |
|---------|-------------|-----------------|
| **Retry + Backoff** | Retries failed workers with exponential delays (1s → 2s → 4s) | Any worker exception |
| **Circuit Breaker** | Stops retrying after N consecutive failures to prevent resource waste | Retry threshold exceeded |
| **Graceful Degradation** | Accepts partial results from failed workers instead of crashing | Circuit breaker opens |
| **Failure Injection** | Simulates worker failures for testing (`--inject-failure` flag) | Manual activation |

```
Worker fails → Retry (1s) → Retry (2s) → Retry (4s) → Circuit OPEN → Degrade → Continue
```

---

## How It Works

### State Schema

The pipeline uses a typed Pydantic state flowing through the LangGraph `StateGraph`:

```python
PipelineState:
  topic: str                    # Input research topic
  plan: Plan                    # Planner output (SubTasks)
  worker_results: [WorkerResult] # Accumulated worker outputs
  judge_assessment: Assessment   # Quality scores + recommendation
  failures: [FailureRecord]     # Tracked failure events
```

### LangGraph Send API

Workers are dispatched in true parallel using `Send()`:

```python
def route_to_workers(state):
    return [
        Send("worker", {
            "topic": state.topic,
            "plan": state.plan,
            "_worker_input": WorkerInput(task=task, worker_type=task.worker_type)
        })
        for task in state.plan.sub_tasks
    ]
```

### Judge Scoring

The Judge evaluates on 4 axes (each 1–10):

- **Completeness** — Were all sub-tasks addressed?
- **Accuracy** — Are the claims well-supported?
- **Consistency** — Do worker results agree?
- **Depth** — Is the analysis substantive?

Decision: `≥8 → ACCEPT` · `5–7 → REWORK` · `<5 → REJECT`

---

## Project Structure

```
multi-agent-pipeline/
├── src/
│   ├── config.py               # Pydantic Settings
│   ├── state.py                # LangGraph state schema
│   ├── graph.py                # Main graph construction + pipeline runner
│   ├── agents/
│   │   ├── base.py             # Base agent with tool-calling loop
│   │   ├── planner.py          # Task decomposition agent
│   │   ├── judge.py            # Quality evaluation agent
│   │   └── workers/
│   │       ├── research.py     # Information gathering worker
│   │       ├── analyst.py      # Comparative analysis worker
│   │       └── fact_checker.py # Claim validation worker
│   ├── tools/
│   │   ├── search.py           # Simulated web search
│   │   ├── analysis.py         # Analysis tools
│   │   └── validation.py       # Fact-checking tools
│   ├── failure/
│   │   ├── handler.py          # Failure record creation and reporting
│   │   ├── retry.py            # Exponential backoff retry
│   │   ├── circuit_breaker.py  # Circuit breaker pattern
│   │   └── injector.py         # Deliberate failure injection
│   ├── observability/
│   │   ├── logger.py           # Structured colored logging
│   │   ├── timeline.py         # Execution timeline tracking
│   │   └── visualizer.py       # Pipeline execution visualization
│   └── api/
│       ├── server.py           # FastAPI server
│       └── schemas.py          # API schemas
├── ui/app.py                   # Streamlit dashboard
├── cli/main.py                 # CLI with Rich output
├── tests/                      # pytest test suite
├── examples/                   # Usage examples
├── images/                     # Screenshots and diagrams
└── docs/                       # Architecture documentation
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Agent Orchestration | LangGraph (StateGraph + Send API) |
| State Management | Pydantic v2 models |
| LLM Integration | LangChain + OpenAI (optional) |
| CLI | Typer |
| Web UI | Streamlit |
| API | FastAPI + Uvicorn |
| Logging | structlog |
| Testing | pytest |

---

## Examples

```bash
# Custom workers example
python examples/custom_workers.py

# Failure handling demo
python examples/with_failure.py

# Basic research
python examples/basic_research.py
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.

# Multi-Agent Research Pipeline

A production-grade multi-agent system built with **LangGraph** that orchestrates parallel research workers with intelligent quality judging and comprehensive failure handling.

The pipeline takes a research topic, decomposes it into parallel sub-tasks, executes them with specialized worker agents, and produces a scored, quality-assessed research output — even when things go wrong.

## Architecture

```mermaid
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
```

## Features

- **Planner Agent** — LLM-powered task decomposition with structured Pydantic output
- **Parallel Workers** — Research, Analysis, and Fact-Checking agents run simultaneously via LangGraph's Send API
- **Tool-Equipped Agents** — Each worker has specialized tools (search, analysis, validation)
- **Judge Agent** — Multi-dimensional quality scoring (completeness, accuracy, coherence, source quality) with accept/revise/reject decisions
- **Rework Loop** — Judge can request one rework cycle for quality improvement
- **Retry with Exponential Backoff** — Automatic retries with configurable delays
- **Circuit Breaker Pattern** — Prevents cascading failures when too many workers fail
- **Graceful Degradation** — Pipeline continues with partial results instead of crashing
- **Failure Injection** — Toggle `INJECT_FAILURE=true` to demonstrate failure handling
- **Detailed Failure Reports** — Every failure is tracked, timestamped, and included in the output
- **Execution Timeline** — Track which agent ran when and for how long
- **Checkpointing** — LangGraph MemorySaver for state persistence
- **Multiple Interfaces** — CLI (Rich/Typer), Streamlit dashboard, FastAPI server

## Quick Start

### Prerequisites

- Python 3.10+
- An OpenAI API key

### Setup

```bash
# Clone the repository
git clone https://github.com/your-username/multi-agent-pipeline.git
cd multi-agent-pipeline

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### Run — Normal Mode

```bash
# CLI
python cli/main.py run "The impact of artificial intelligence on healthcare"

# With verbose logging
python cli/main.py run "Climate change mitigation strategies" --verbose
```

### Run — Failure Demo Mode

This is the showcase: watch the pipeline handle a worker failure gracefully.

```bash
# Inject a failure into the fact-checker worker
python cli/main.py run "The future of renewable energy" --inject-failure

# Target a different worker
python cli/main.py run "Quantum computing applications" --inject-failure --failure-target research

# Or run the dedicated demo script
python examples/with_failure.py
```

What you will see:
1. Planner creates a structured research plan with 3-4 sub-tasks
2. Workers are dispatched in parallel
3. The targeted worker **fails** with a realistic error
4. **Retry logic** kicks in with exponential backoff (attempt 1, wait 1s, attempt 2, wait 2s...)
5. After retries exhaust: **graceful degradation** — the pipeline continues
6. The **Judge** notes the missing data and adjusts quality scores downward
7. The **final output** includes a failure report explaining what happened and why

### Run — Streamlit Dashboard

```bash
streamlit run ui/app.py
```

### Run — FastAPI Server

```bash
# Start the server
python -m src.api.server

# Call the API
curl -X POST http://localhost:8000/pipeline/run \
  -H "Content-Type: application/json" \
  -d '{"topic": "AI in healthcare", "inject_failure": true}'
```

## Usage Examples

### Python API

```python
from src.config import Settings
from src.graph import run_pipeline

# Normal run
output = run_pipeline("The future of quantum computing")
print(output.synthesized_result)
print(f"Score: {output.judge_assessment.scores.overall}/10")

# With failure injection
settings = Settings(inject_failure=True, failure_target_worker="fact_checker")
output = run_pipeline("Renewable energy trends", settings=settings)
print(output.failure_report)
```

### CLI Commands

```bash
# Run pipeline
python cli/main.py run "topic" [--inject-failure] [--model gpt-4o] [--verbose]

# Show pipeline graph (ASCII)
python cli/main.py graph

# Output Mermaid diagram
python cli/main.py mermaid
```

## How to Extend with Custom Workers

See `examples/custom_workers.py` for a complete example.

1. Create a worker class extending `BaseAgent`:
```python
from src.agents.base import BaseAgent

class SummarizerWorker(BaseAgent):
    def __init__(self, llm):
        super().__init__(name="summarizer", llm=llm, system_prompt="...", tools=[...])
    
    def summarize(self, task_description: str) -> str:
        return self.invoke(f"Summarize: {task_description}")
```

2. Register in `src/graph.py`'s `_run_worker_core` function:
```python
elif worker_input.worker_type == "summarizer":
    worker = SummarizerWorker(llm)
    return worker.summarize(worker_input.task_description)
```

3. Include sub-tasks with `worker_type="summarizer"` in plans.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/pipeline/run` | Execute the pipeline |

### POST `/pipeline/run`

Request body:
```json
{
  "topic": "Research topic",
  "inject_failure": false,
  "failure_target": "fact_checker",
  "max_retries": 2,
  "thread_id": "my-thread"
}
```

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
│   │   └── visualizer.py       # Mermaid diagram generation
│   └── api/
│       ├── server.py           # FastAPI server
│       └── schemas.py          # API schemas
├── ui/app.py                   # Streamlit dashboard
├── cli/main.py                 # CLI with Rich output
├── tests/                      # Comprehensive test suite
├── examples/                   # Usage examples
└── docs/                       # Architecture documentation
```

## Tech Stack

- **[LangGraph](https://github.com/langchain-ai/langgraph)** — Agent orchestration with StateGraph and Send API
- **[LangChain](https://github.com/langchain-ai/langchain)** — LLM abstraction and tool framework
- **[OpenAI](https://platform.openai.com/)** — Default LLM provider (GPT-4o-mini)
- **[Pydantic](https://docs.pydantic.dev/)** — Data validation and settings management
- **[FastAPI](https://fastapi.tiangolo.com/)** — HTTP API server
- **[Streamlit](https://streamlit.io/)** — Interactive dashboard
- **[Rich](https://github.com/Textualize/rich)** — Terminal formatting
- **[Typer](https://typer.tiangolo.com/)** — CLI framework

## Running Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

## License

MIT License. See [LICENSE](LICENSE) for details.

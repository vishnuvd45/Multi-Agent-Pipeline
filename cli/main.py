"""CLI interface for the multi-agent pipeline."""

from __future__ import annotations

import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.config import Settings
from src.graph import run_pipeline
from src.observability.logger import setup_logging
from src.observability.visualizer import generate_mermaid_diagram, print_ascii_graph

app = typer.Typer(
    name="multi-agent",
    help="Multi-Agent Research Pipeline — Plan, Execute, Judge, Handle Failures",
)
console = Console()


@app.command()
def run(
    topic: str = typer.Argument(help="Research topic or question"),
    inject_failure: bool = typer.Option(
        False,
        "--inject-failure",
        "-f",
        help="Inject a deliberate failure into one worker for demo",
    ),
    failure_target: str = typer.Option(
        "fact_checker",
        "--failure-target",
        help="Which worker to inject failure into",
    ),
    max_retries: int = typer.Option(2, "--max-retries", "-r", help="Max retry attempts"),
    model: str = typer.Option("gpt-4o-mini", "--model", "-m", help="LLM model name"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose logging"),
) -> None:
    """Run the multi-agent pipeline on a research topic."""
    setup_logging("DEBUG" if verbose else "INFO")

    # Header
    console.print()
    console.print(
        Panel(
            f"[bold]Multi-Agent Research Pipeline[/bold]\n"
            f"Topic: [cyan]{topic}[/cyan]\n"
            f"Failure Injection: [{'red' if inject_failure else 'green'}]"
            f"{'ENABLED' if inject_failure else 'disabled'}[/]\n"
            f"Model: {model}",
            title="Pipeline Configuration",
            border_style="blue",
        )
    )

    settings = Settings(
        inject_failure=inject_failure,
        failure_target_worker=failure_target,
        max_retries=max_retries,
        model_name=model,
    )

    with console.status("[bold green]Running pipeline..."):
        output = run_pipeline(topic=topic, settings=settings)

    # Display results
    console.print()
    console.print(Panel("[bold green]Pipeline Complete[/bold green]", border_style="green"))
    console.print()

    # Plan
    console.print("[bold cyan]Plan Summary:[/bold cyan]")
    console.print(f"  {output.plan_summary}\n")

    # Worker results table
    table = Table(title="Worker Results", show_header=True, header_style="bold magenta")
    table.add_column("Task ID", style="dim")
    table.add_column("Worker Type")
    table.add_column("Status")
    table.add_column("Confidence")
    table.add_column("Time (s)")
    table.add_column("Retries")

    for r in output.worker_results:
        status_style = {
            "success": "green",
            "partial": "yellow",
            "failed": "red",
        }.get(r.status, "white")

        table.add_row(
            r.task_id,
            r.worker_type,
            Text(r.status.upper(), style=status_style),
            f"{r.confidence:.0%}",
            f"{r.execution_time_seconds:.2f}",
            str(r.retry_count),
        )

    console.print(table)
    console.print()

    # Failure report
    if output.failure_report and "No failures" not in output.failure_report:
        console.print(
            Panel(
                output.failure_report,
                title="[bold red]Failure Report[/bold red]",
                border_style="red",
            )
        )
        console.print()

    # Judge assessment
    if output.judge_assessment:
        a = output.judge_assessment
        scores_table = Table(
            title="Judge Assessment", show_header=True, header_style="bold"
        )
        scores_table.add_column("Dimension")
        scores_table.add_column("Score", justify="center")

        for dim_name, dim_val in [
            ("Completeness", a.scores.completeness),
            ("Accuracy", a.scores.accuracy),
            ("Coherence", a.scores.coherence),
            ("Source Quality", a.scores.source_quality),
            ("Overall", a.scores.overall),
        ]:
            color = "green" if dim_val >= 7 else "yellow" if dim_val >= 5 else "red"
            scores_table.add_row(dim_name, Text(f"{dim_val}/10", style=color))

        console.print(scores_table)
        console.print(f"\n[bold]Recommendation:[/bold] {a.recommendation.upper()}")
        if a.failure_impact:
            console.print(f"[bold]Failure Impact:[/bold] {a.failure_impact}")
        console.print()

    # Synthesized output
    console.print(
        Panel(
            output.synthesized_result,
            title="[bold]Final Synthesized Output[/bold]",
            border_style="cyan",
        )
    )

    console.print(
        f"\n[dim]Total execution time: {output.total_execution_time_seconds:.2f}s[/dim]\n"
    )


@app.command()
def graph() -> None:
    """Display the pipeline graph structure."""
    console.print(print_ascii_graph())


@app.command()
def mermaid() -> None:
    """Output the Mermaid diagram for the pipeline graph."""
    console.print(generate_mermaid_diagram())


if __name__ == "__main__":
    app()

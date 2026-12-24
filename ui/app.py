"""Streamlit dashboard for the multi-agent pipeline."""

from __future__ import annotations

import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

from src.config import Settings
from src.graph import run_pipeline

st.set_page_config(
    page_title="Multi-Agent Research Pipeline",
    page_icon="🔬",
    layout="wide",
)

st.title("Multi-Agent Research Pipeline")
st.markdown(
    "A LangGraph-based pipeline with parallel workers, intelligent judging, "
    "and production-grade failure handling."
)

# Sidebar configuration
st.sidebar.header("Pipeline Configuration")

topic = st.sidebar.text_area(
    "Research Topic",
    value="The impact of artificial intelligence on the job market",
    height=100,
)

model_name = st.sidebar.selectbox(
    "LLM Model",
    ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
    index=0,
)

inject_failure = st.sidebar.checkbox(
    "Inject Failure (Demo Mode)",
    value=False,
    help="Deliberately fail one worker to demonstrate failure handling",
)

failure_target = st.sidebar.selectbox(
    "Failure Target Worker",
    ["fact_checker", "research", "analyst"],
    index=0,
    disabled=not inject_failure,
)

max_retries = st.sidebar.slider("Max Retries", 0, 5, 2)
temperature = st.sidebar.slider("Temperature", 0.0, 2.0, 0.7, 0.1)

# Mermaid diagram in sidebar
with st.sidebar.expander("Pipeline Architecture"):
    st.markdown("""
    ```
    START -> PLANNER -> [Workers in Parallel]
         -> JUDGE -> SYNTHESIZE -> OUTPUT

    On failure:
      Worker -> Retry (exponential backoff)
      If retry exhausted -> Circuit Breaker check
      If CB open -> Abort
      Else -> Graceful degradation
    ```
    """)

# Run pipeline
if st.sidebar.button("Run Pipeline", type="primary", use_container_width=True):
    settings = Settings(
        model_name=model_name,
        temperature=temperature,
        inject_failure=inject_failure,
        failure_target_worker=failure_target,
        max_retries=max_retries,
    )

    # Phase indicators
    phase_placeholder = st.empty()
    progress_bar = st.progress(0)

    # Phase 1: Planning
    phase_placeholder.info("Phase 1/4: Planner agent decomposing topic...")
    progress_bar.progress(10)

    try:
        output = run_pipeline(topic=topic, settings=settings)

        progress_bar.progress(100)
        phase_placeholder.success("Pipeline complete!")

        # Display results in tabs
        tab_plan, tab_results, tab_failures, tab_judge, tab_output, tab_timeline = (
            st.tabs([
                "Plan",
                "Worker Results",
                "Failure Report",
                "Judge Assessment",
                "Final Output",
                "Timeline",
            ])
        )

        # Plan tab
        with tab_plan:
            st.subheader("Research Plan")
            st.write(f"**Topic:** {output.topic}")
            st.write(f"**Summary:** {output.plan_summary}")

        # Worker results tab
        with tab_results:
            st.subheader("Worker Results")
            for r in output.worker_results:
                status_color = {
                    "success": "green",
                    "partial": "orange",
                    "failed": "red",
                }.get(r.status, "gray")

                with st.expander(
                    f":{status_color}[{r.status.upper()}] {r.worker_type} — {r.task_id}",
                    expanded=r.status != "success",
                ):
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Confidence", f"{r.confidence:.0%}")
                    col2.metric("Time", f"{r.execution_time_seconds:.2f}s")
                    col3.metric("Retries", r.retry_count)

                    if r.content:
                        st.markdown(r.content)
                    if r.error_message:
                        st.error(r.error_message)

        # Failure report tab
        with tab_failures:
            st.subheader("Failure Report")
            if output.failure_report and "No failures" not in output.failure_report:
                st.warning("Failures were detected during pipeline execution")
                st.code(output.failure_report)
            else:
                st.success("No failures occurred during execution")

        # Judge assessment tab
        with tab_judge:
            st.subheader("Judge Assessment")
            if output.judge_assessment:
                a = output.judge_assessment

                cols = st.columns(5)
                for col, (name, score) in zip(
                    cols,
                    [
                        ("Completeness", a.scores.completeness),
                        ("Accuracy", a.scores.accuracy),
                        ("Coherence", a.scores.coherence),
                        ("Source Quality", a.scores.source_quality),
                        ("Overall", a.scores.overall),
                    ],
                ):
                    col.metric(name, f"{score}/10")

                st.markdown(f"**Recommendation:** {a.recommendation.upper()}")

                if a.strengths:
                    st.markdown("**Strengths:**")
                    for s in a.strengths:
                        st.markdown(f"- {s}")

                if a.weaknesses:
                    st.markdown("**Weaknesses:**")
                    for w in a.weaknesses:
                        st.markdown(f"- {w}")

                if a.failure_impact:
                    st.markdown(f"**Failure Impact:** {a.failure_impact}")

                if a.detailed_feedback:
                    st.markdown(f"**Detailed Feedback:** {a.detailed_feedback}")

        # Final output tab
        with tab_output:
            st.subheader("Synthesized Output")
            st.code(output.synthesized_result, language=None)

        # Timeline tab
        with tab_timeline:
            st.subheader("Execution Timeline")
            for evt in output.timeline:
                icon = {"completed": "✓", "failed": "✗"}.get(evt.status, "~")
                st.markdown(
                    f"**{icon} {evt.agent}** — {evt.action} "
                    f"({evt.duration_seconds:.2f}s) [{evt.status}]"
                )
                if evt.details:
                    st.caption(evt.details)

            st.metric(
                "Total Execution Time",
                f"{output.total_execution_time_seconds:.2f}s",
            )

    except Exception as exc:
        progress_bar.progress(0)
        phase_placeholder.error(f"Pipeline failed: {exc}")
        st.exception(exc)

else:
    st.info("Configure settings in the sidebar and click 'Run Pipeline' to start.")

    # Show architecture by default
    st.subheader("Pipeline Architecture")
    st.markdown("""
    This pipeline demonstrates a multi-agent system with:

    1. **Planner Agent** — Decomposes a research topic into parallel sub-tasks
    2. **Worker Agents** — Execute sub-tasks in parallel (Research, Analysis, Fact-Checking)
    3. **Judge Agent** — Evaluates output quality with scoring and can request rework
    4. **Failure Handling** — Retry with exponential backoff, circuit breaker, graceful degradation

    Toggle **Inject Failure** in the sidebar to see the failure handling in action.
    """)

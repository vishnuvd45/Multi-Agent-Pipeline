"""Execution timeline tracking for pipeline observability."""

from __future__ import annotations

import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Generator

from src.state import TimelineEvent


class ExecutionTimeline:
    """Tracks the timing and sequence of agent operations.

    Usage:
        timeline = ExecutionTimeline()
        with timeline.track("planner", "decompose_topic") as event:
            # do work
            event.details = "Created 4 sub-tasks"
    """

    def __init__(self) -> None:
        self._events: list[TimelineEvent] = []
        self._start_time: float | None = None

    def start(self) -> None:
        """Mark the pipeline start time."""
        self._start_time = time.monotonic()

    @property
    def elapsed_seconds(self) -> float:
        """Seconds since the pipeline started."""
        if self._start_time is None:
            return 0.0
        return time.monotonic() - self._start_time

    @contextmanager
    def track(
        self, agent: str, action: str
    ) -> Generator[TimelineEvent, None, None]:
        """Context manager to track an agent action.

        Args:
            agent: Name of the agent performing the action.
            action: Description of the action being performed.

        Yields:
            A TimelineEvent that can be updated with details.
        """
        event = TimelineEvent(
            agent=agent,
            action=action,
            start_time=datetime.now(timezone.utc).isoformat(),
            status="running",
        )
        start = time.monotonic()

        try:
            yield event
            event.status = "completed"
        except Exception as exc:
            event.status = "failed"
            event.details = f"Error: {type(exc).__name__}: {exc}"
            raise
        finally:
            event.end_time = datetime.now(timezone.utc).isoformat()
            event.duration_seconds = round(time.monotonic() - start, 3)
            self._events.append(event)

    def add_event(self, event: TimelineEvent) -> None:
        """Add a pre-built event to the timeline."""
        self._events.append(event)

    @property
    def events(self) -> list[TimelineEvent]:
        """All recorded timeline events."""
        return list(self._events)

    def format_timeline(self) -> str:
        """Produce a human-readable timeline report."""
        if not self._events:
            return "No timeline events recorded."

        lines = ["=== Execution Timeline ===\n"]

        for i, evt in enumerate(self._events, 1):
            status_icon = {
                "completed": "+",
                "failed": "X",
                "running": "~",
                "started": "~",
            }.get(evt.status, "?")

            lines.append(
                f"  [{status_icon}] Step {i}: {evt.agent} -> {evt.action} "
                f"({evt.duration_seconds:.2f}s) [{evt.status}]"
            )
            if evt.details:
                lines.append(f"      Details: {evt.details}")

        total = sum(e.duration_seconds for e in self._events)
        lines.append(f"\nTotal tracked time: {total:.2f}s")
        return "\n".join(lines)

    def reset(self) -> None:
        """Clear all events and reset the timeline."""
        self._events.clear()
        self._start_time = None

"""Application-owned dependencies for human baseline session workflows.

Implementations are supplied by the plugin composition boundary. None of these
interfaces requires a QGIS or Qt runtime.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol


class EventTracker(Protocol):
    """Append events and expose their location and count."""

    events_path: Path
    event_count: int

    def record(self, event: str, **fields: Any) -> dict[str, Any]:
        """Append one event and return its stored representation."""


class SessionPorts(Protocol):
    """Task, clock, persistence and host-fact operations for a session."""

    def resolve_task(self, base_dir: str | Path, task_id: str) -> tuple[Path, Path]:
        """Resolve a task definition and its fixture."""

    def now(self) -> datetime:
        """Return the current UTC time."""

    def allocate(self, task_yaml: Path, task_id: str, started: datetime) -> Path:
        """Allocate a fresh session directory."""

    def tracker(self, output_dir: Path, started: datetime) -> EventTracker:
        """Create an event tracker for the session."""

    def digest(self, path: Path) -> str:
        """Hash one input file."""

    def outputs(self, output_dir: Path) -> list[dict[str, Any]]:
        """Collect output evidence."""

    def versions(self) -> dict[str, str | None]:
        """Obtain known software versions."""

    def identity(self) -> dict[str, str]:
        """Obtain non-identifying host facts."""

    def write_record(
        self, path: Path, record: dict[str, Any], before_replace: Callable[[], Any]
    ) -> None:
        """Atomically write the record after the terminal event."""

    def write_abandoned(self, output_dir: Path, payload: dict[str, Any]) -> Path:
        """Write the abandonment marker."""


class ObservationSubscription(Protocol):
    """A session-owned subscription which gates and disconnects host callbacks."""

    def pause(self) -> None:
        """Stop accepting observations and wait for in-flight callbacks."""

    def resume(self) -> None:
        """Resume observation after a recoverable failure."""

    def close(self) -> None:
        """Disconnect this session's callbacks."""

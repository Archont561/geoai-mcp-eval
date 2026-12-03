"""Properties of session lifecycle through in-memory ports."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from experiment_plugin.session import abandon_session, start_session


class FakeTracker:
    def __init__(self, path: Path) -> None:
        self.events_path = path / "events.jsonl"
        self.events: list[str] = []
        self.event_count = 0

    def record(self, event: str, **fields: Any) -> dict[str, Any]:
        self.events.append(event)
        self.event_count += 1
        return {"event": event, "ts": "2025-01-01T00:00:00+00:00", **fields}


class FakePorts:
    def __init__(self, fail: bool = False) -> None:
        self.events = FakeTracker(Path("output"))
        self.record: dict[str, Any] | None = None
        self.marker: dict[str, Any] | None = None
        self.fail = fail
        self.clock = datetime(2025, 1, 1, tzinfo=UTC)

    def resolve_task(self, base_dir: str | Path, task_id: str) -> tuple[Path, Path]:
        return Path("task.yaml"), Path("fixture.json")

    def now(self) -> datetime:
        value = self.clock
        self.clock += timedelta(minutes=1)
        return value

    def allocate(self, task_yaml: Path, task_id: str, started: datetime) -> Path:
        return Path("output")

    def tracker(self, output_dir: Path, started: datetime) -> FakeTracker:
        return self.events

    def digest(self, path: Path) -> str:
        return "digest"

    def outputs(self, output_dir: Path) -> list[dict[str, Any]]:
        return []

    def versions(self) -> dict[str, str | None]:
        return {"qgis": None}

    def identity(self) -> dict[str, str]:
        return {}

    def write_record(self, path: Path, record: dict[str, Any], before_replace: Any) -> None:
        if self.fail:
            raise OSError("write failed")
        before_replace()
        self.record = record

    def write_abandoned(self, output_dir: Path, payload: dict[str, Any]) -> Path:
        if self.fail:
            raise OSError("write failed")
        self.marker = payload
        return output_dir / "session-abandoned.json"


@given(abandon=st.booleans(), fail=st.booleans())
def test_session_lifecycle_through_ports(abandon: bool, fail: bool) -> None:
    ports = FakePorts(fail)
    session = start_session("task", Path("suite"), ports=ports)
    assert ports.events.events == ["session_start"]
    if fail:
        with pytest.raises(OSError, match="write failed"):
            abandon_session(session) if abandon else session.finish()
        assert session.status == "in_progress"
        return
    if abandon:
        abandon_session(session)
        assert ports.marker is not None and not ports.marker["record_written"]
        assert ports.record is None
        assert ports.events.events == ["session_start", "session_abandoned"]
    else:
        session.finish()
        assert ports.record is not None
        assert ports.record["session"]["elapsed_minutes"] == 1
        assert ports.record["consent"]["obtained"] is None
        assert ports.events.events == ["session_start", "session_end"]

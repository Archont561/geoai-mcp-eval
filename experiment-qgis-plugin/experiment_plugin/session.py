"""Human-baseline session recorder for the experiment plugin.

No top-level QGIS, Qt, or qgis-sdk imports — the recorder is testable outside
QGIS. Plugin actions and host-observation hooks supply session events; the
record it produces mirrors
`experiment/tasks/human-reference-record.template.json` as closely as the host
can truthfully provide. Fields the host cannot know (consent, oracle gate
results, evidence storage reference) stay null — never invented.

Outputs (in the task's gitignored baseline dir; one subdirectory per session):
  <task YAML dir>/baselines/<task_id>/session-<started_at_utc>/events.jsonl
  <task YAML dir>/baselines/<task_id>/session-<started_at_utc>/human-reference-record.json
Both files live in the session's own directory; the record is written at end_session.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from experiment_plugin import __version__, _io
from experiment_plugin.metrics import (
    ManualActionGroup,
    MetricsStatus,
    ProcessingExecution,
    SessionMetricsState,
    SessionStatus,
    TrajectoryOrigin,
    normalize_timestamp,
    sanitize_parameters,
)
from experiment_plugin.session_support import _session_io, _tasks, _versions
from experiment_plugin.session_support._session_io import (
    RECORD_VERSION,
    TEMPLATE_KEYS,
    template_skeleton,
)
from experiment_plugin.session_support._session_ports import EventTracker, SessionPorts
from experiment_plugin.session_support._tasks import (
    BehaviorTracker,
    baseline_dir_for,
    find_task_yaml,
    resolve_task_dir,
    sha256_file,
    task_fixture,
    utc_now,
)

# Single source of truth is experiment_plugin.__version__. pyproject.toml carries the
# same literal because qgis-sdk build reads [project] version statically (it rejects
# PEP 621 dynamic with META002); test_version_is_single_sourced pins the two equal.
RECORDER_VERSION = __version__

__all__ = [
    "RECORDER_VERSION",
    "RECORD_VERSION",
    "TEMPLATE_KEYS",
    "HumanBaselineSession",
    "MetricsStatus",
    "SessionStatus",
    "TrajectoryOrigin",
    "abandon_session",
    "default_session_ports",
    "discover_task_dir",
    "host_identity",
    "host_software_versions",
    "render_log",
    "sha256_file",
    "start_session",
    "template_skeleton",
]


def discover_task_dir(*, cwd: Path | None = None, anchor: Path | None = None) -> Path:
    """Locate experiment/tasks from cwd ancestors, then package ancestors."""
    return _tasks.discover_task_dir(cwd=cwd, anchor=anchor or Path(__file__))


def host_software_versions() -> dict[str, str | None]:
    """Best-effort versions; each is None when the host did not say."""
    return _versions.host_software_versions()


def host_identity() -> dict[str, str]:
    """Non-identifying environment facts (no hostname, no user name)."""
    return _versions.host_identity()


class _DefaultSessionPorts:
    """Compose the existing filesystem, clock, task and host implementations."""

    def resolve_task(self, base_dir: str | Path, task_id: str) -> tuple[Path, Path]:
        task_yaml = find_task_yaml(resolve_task_dir(base_dir), task_id)
        return task_yaml, task_fixture(task_yaml)

    def now(self) -> datetime:
        return utc_now()

    def allocate(self, task_yaml: Path, task_id: str, started: datetime) -> Path:
        return _session_io.allocate_session_dir(baseline_dir_for(task_yaml, task_id), started)

    def tracker(self, output_dir: Path, started: datetime) -> EventTracker:
        return BehaviorTracker(events_path=output_dir / "events.jsonl", started_at=started)

    def digest(self, path: Path) -> str:
        return sha256_file(path)

    def outputs(self, output_dir: Path) -> list[dict[str, Any]]:
        return _session_io.collect_session_outputs(output_dir)

    def versions(self) -> dict[str, str | None]:
        return host_software_versions()

    def identity(self) -> dict[str, str]:
        return host_identity()

    def write_record(
        self, path: Path, record: dict[str, Any], before_replace: Callable[[], Any]
    ) -> None:
        _io.write_atomic_text(
            path,
            _io.format_json(record),
            prefix=".human-reference-record-",
            before_replace=before_replace,
        )

    def write_abandoned(self, output_dir: Path, payload: dict[str, Any]) -> Path:
        return _session_io.write_abandoned_marker(output_dir, payload)


def default_session_ports() -> SessionPorts:
    """Compose the production dependencies for a session workflow."""
    return _DefaultSessionPorts()


@dataclass
class HumanBaselineSession:
    """One start→end human-baseline session for one task."""

    task_id: str
    task_yaml: Path
    fixture: Path
    output_dir: Path
    tracker: EventTracker
    started_at: datetime
    participant_code: str | None = None
    # None = the host did not verify network isolation (every host today); never
    # default to True, which would fabricate an offline session the host never enforced.
    network_disabled: bool | None = None
    metrics: SessionMetricsState = field(default_factory=SessionMetricsState)
    status: SessionStatus = SessionStatus.IN_PROGRESS
    ports: SessionPorts = field(default_factory=_DefaultSessionPorts, repr=False, compare=False)

    # -- events -----------------------------------------------------------

    def log(self, event: str, source: str | None = None, **fields: Any) -> None:
        self.metrics.note_observation_source(source)
        self.metrics.raw_event_count += 1
        self.tracker.record(event, source=source, **fields)

    def record_processing_execution(
        self,
        algorithm_id: str,
        *,
        parameters: Any = None,
        history_entry_id: int | None = None,
        entry_timestamp: Any = None,
    ) -> dict[str, Any]:
        clean_params = sanitize_parameters(parameters)
        clean_ts = normalize_timestamp(entry_timestamp)
        entry = self.tracker.record(
            "processing_algorithm",
            source="host:processing",
            algorithm_id=algorithm_id,
            parameters=clean_params,
            history_entry_id=history_entry_id,
            entry_timestamp=clean_ts,
        )
        self.metrics.processing_executions.append(
            ProcessingExecution(
                ts=entry["ts"],
                algorithm_id=algorithm_id,
                parameters=clean_params,
                history_entry_id=history_entry_id,
                entry_timestamp=clean_ts,
            )
        )
        return entry

    def record_unparsed_processing_entry(
        self, *, history_entry_id: int | None = None, detail: str = "missing algorithm_id"
    ) -> dict[str, Any]:
        self.metrics.processing_history_incomplete = True
        self.metrics.note_observation_source("host:processing")
        self.metrics.raw_event_count += 1
        return self.tracker.record(
            "processing_history_unparsed",
            source="host:processing",
            history_entry_id=history_entry_id,
            detail=detail,
        )

    def record_manual_action_group(
        self, action_group: str, *, tool: str | None = None
    ) -> dict[str, Any]:
        clean_group = action_group.strip()
        if not clean_group:
            raise ValueError("action_group must be non-empty")
        clean_tool = tool.strip() if isinstance(tool, str) and tool.strip() else None
        entry = self.tracker.record(
            "manual_action_group",
            source="manual",
            action_group=clean_group,
            tool=clean_tool,
        )
        self.metrics.manual_action_groups.append(
            ManualActionGroup(ts=entry["ts"], action_group=clean_group, tool=clean_tool)
        )
        return entry

    def set_hook_status(
        self, connected: list[str], failures: list[str], *, processing_connected: bool
    ) -> None:
        self.metrics.hooks_connected = list(connected)
        self.metrics.hook_failures = list(failures)
        self.metrics.processing_hook_connected = processing_connected

    # -- finish -----------------------------------------------------------

    def _collect_outputs(self) -> list[dict[str, Any]]:
        return self.ports.outputs(self.output_dir)

    def _session_section(
        self,
        ended: datetime,
        steps: int | None,
        tools: list[str] | None,
        metrics_status: str,
    ) -> dict[str, Any]:
        return {
            "started_at_utc": self.started_at.isoformat(),
            "ended_at_utc": ended.isoformat(),
            "elapsed_minutes": round((ended - self.started_at).total_seconds() / 60, 2),
            "steps": steps,
            "tools": tools,
            "metrics_status": metrics_status,
            "software_versions": self.ports.versions(),
            "network_disabled": self.network_disabled,
            "deviations_or_interruptions": [],
        }

    def _build_record(
        self,
        ended: datetime,
        outputs: list[dict[str, Any]],
        *,
        manual_review_complete: bool = False,
    ) -> dict[str, Any]:
        record = template_skeleton()
        record.update(
            {
                "status": SessionStatus.RECORDED,
                "task_id": self.task_id,
                "task_file_sha256": self.ports.digest(self.task_yaml),
                "fixture_path": str(self.fixture),
                "fixture_sha256": self.ports.digest(self.fixture),
                "participant_code": self.participant_code,
            }
        )
        steps, tools, metrics_status, study_metrics = self.metrics.build_summary(
            manual_review_complete=manual_review_complete
        )
        record["session"].update(self._session_section(ended, steps, tools, metrics_status))
        record["study_metrics"] = study_metrics
        record["observations"] = self.metrics.build_observations()
        record["outputs"] = outputs
        record["recorder"] = f"experiment-plugin session recorder v{RECORDER_VERSION}"
        record["environment"] = self.ports.identity()
        record["events_path"] = "events.jsonl"
        return record

    def finish(self, *, manual_review_complete: bool = False) -> Path:
        ended = self.ports.now()
        outputs = self._collect_outputs()
        record = self._build_record(ended, outputs, manual_review_complete=manual_review_complete)
        record_path = self.output_dir / "human-reference-record.json"
        # Publish beside the event log only after its terminal event is written.
        self.ports.write_record(
            record_path, record, lambda: self.tracker.record("session_end", outputs=len(outputs))
        )
        self.status = SessionStatus.RECORDED
        return record_path


def render_log(session: HumanBaselineSession) -> str:
    """Human-readable rendering of a session's event log, for display and export."""
    return _session_io.render_session_log(
        task_id=session.task_id,
        output_dir=session.output_dir,
        started_at=session.started_at,
        status=session.status,
        events_path=session.tracker.events_path,
    )


def _abandoned_payload(
    session: HumanBaselineSession, abandoned_at: datetime, reason: str
) -> dict[str, Any]:
    return {
        "task_id": session.task_id,
        "abandoned_at_utc": abandoned_at.isoformat(),
        "reason": reason,
        "started_at_utc": session.started_at.isoformat(),
        "event_count": session.tracker.event_count,
        "observation_sources": list(session.metrics.observation_sources),
        "processing_executions": len(session.metrics.processing_executions),
        "manual_action_groups": len(session.metrics.manual_action_groups),
        "record_written": False,
    }


def abandon_session(session: HumanBaselineSession, reason: str = "user requested") -> Path:
    """Abandon a session without writing human-reference-record.json."""
    session.tracker.record("session_abandoned", reason=reason)
    payload = _abandoned_payload(session, session.ports.now(), reason)
    marker = session.ports.write_abandoned(session.output_dir, payload)
    session.status = SessionStatus.ABANDONED
    return marker


def _record_start(session: HumanBaselineSession) -> None:
    session.tracker.record(
        "session_start",
        task_id=session.task_id,
        task_file_sha256=session.ports.digest(session.task_yaml),
        fixture_sha256=session.ports.digest(session.fixture),
    )


def start_session(
    task_id: str,
    base_dir: str | Path,
    *,
    participant_code: str | None = None,
    network_disabled: bool | None = None,
    ports: SessionPorts | None = None,
) -> HumanBaselineSession:
    active_ports = ports if ports is not None else default_session_ports()
    task_yaml, fixture = active_ports.resolve_task(base_dir, task_id)
    started = active_ports.now()
    output_dir = active_ports.allocate(task_yaml, task_id, started)
    tracker = active_ports.tracker(output_dir, started)
    session = HumanBaselineSession(
        task_id=task_id,
        task_yaml=task_yaml,
        fixture=fixture,
        output_dir=output_dir,
        tracker=tracker,
        started_at=started,
        participant_code=participant_code or None,
        network_disabled=network_disabled,
        ports=active_ports,
    )
    _record_start(session)
    return session

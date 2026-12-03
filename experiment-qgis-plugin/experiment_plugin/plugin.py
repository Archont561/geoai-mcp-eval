"""Experiment Plugin: human-baseline session recorder (plus hello demo)."""

from __future__ import annotations

import os

from qgis_sdk import QgisSdkPlugin, menu
from qgis_sdk.core import PluginContext

from experiment_plugin.observation import host_observation
from experiment_plugin.review import _review as session_review
from experiment_plugin.runtime import session_lifecycle
from experiment_plugin.runtime.session_resources import SessionResources
from experiment_plugin.session import _session as baseline
from experiment_plugin.session import _state
from experiment_plugin.ui.panel import SessionPanelDialog

DEFAULT_TASK_ID = _state.DEFAULT_TASK_ID
_ACTIVE = _state.ACTIVE
_LAST = _state.LAST
_K_SESSION = _state.SESSION_KEY

app = QgisSdkPlugin(id="experiment_plugin", title="Experiment Plugin")


app.add_surface(SessionPanelDialog)


@app.action(id="hello", title="Hello")
def hello(_ctx: PluginContext, name: str) -> str:
    """Return a greeting for the given name."""
    return f"Hello, {name}!"


def _task_dir(base_dir: str) -> str:
    explicit = base_dir.strip()
    if explicit:
        return explicit
    from_env = (os.environ.get("EXPERIMENT_TASK_DIR") or "").strip()
    if from_env:
        return from_env
    return str(baseline.discover_task_dir())


def _active_session_error() -> str | None:
    active = _ACTIVE[_K_SESSION]
    if active is None:
        return None
    started = active.started_at.isoformat()
    return f"session already active for {active.task_id} — end it first (started {started})"


@app.action(id="start_session", title="Start human-baseline session")
def start_session(
    _ctx: PluginContext,
    task_id: str = DEFAULT_TASK_ID,
    base_dir: str = "",
    participant_code: str = "",
) -> str:
    """Start recording a human-baseline session for TASK_ID."""
    if (error := _active_session_error()) is not None:
        return error
    try:
        session = baseline.start_session(
            task_id,
            _task_dir(base_dir),
            participant_code=participant_code or None,
            ports=baseline.default_session_ports(),
        )
    except (FileNotFoundError, KeyError) as exc:
        return f"cannot start session: {exc}"
    return session_lifecycle.activate_session(
        session, _ctx, subscribe=host_observation.connect_host_hooks
    )


@menu("Plugins/Experiment Plugin")
@app.action(id="show_timer", title="Show session panel")
def show_timer(ctx: PluginContext) -> str:
    """Open the tabbed session panel (Timer tab + Logs tab)."""
    session_ = _ACTIVE[_K_SESSION]
    has = getattr(ctx, "has", None)
    ui = ctx.ui if callable(has) and has("ui") else None
    if ui is None:
        if session_ is None:
            return "no active session — start one first"
        return "session panel needs a GUI host (QGIS Desktop); this host has no ui capability"
    if session_ is None:
        ui.open(SessionPanelDialog, initial={})
        return "session panel opened (no active session yet — press Start)"
    ui.open(
        SessionPanelDialog,
        initial={"started_at": session_.started_at.isoformat(), "task_id": session_.task_id},
    )
    return f"session panel opened for task {session_.task_id}"


@app.action(id="log_note", title="Log session note")
def log_note(_ctx: PluginContext, message: str) -> str:
    """Record a note/deviation/interruption in the active session's event log."""
    session = _ACTIVE[_K_SESSION]
    if session is None:
        return "no active session"
    session.log("note", source="note", message=message)
    return f"note recorded ({session.tracker.event_count} events so far)"


@app.action(id="log_manual_action", title="Log manual action group")
def log_manual_action(_ctx: PluginContext, action_group: str, tool: str = "") -> str:
    """Record one manually identified GIS action group without fabricating a tool."""
    session = _ACTIVE[_K_SESSION]
    if session is None:
        return "no active session"
    try:
        session.record_manual_action_group(action_group, tool=tool or None)
    except ValueError:
        return "manual action group description is required"
    count = len(session.metrics.manual_action_groups)
    return f"manual action group recorded ({count} manual groups so far)"


@app.action(id="abandon_session", title="Abandon human-baseline session")
def abandon_session(_ctx: PluginContext) -> str:
    """Abandon the active session WITHOUT writing human-reference-record.json."""
    session = _ACTIVE[_K_SESSION]
    if session is None:
        return "no active session"
    resources: SessionResources | None = _state.RUNTIME[_state.RESOURCES_KEY]
    lifecycle = session_lifecycle.SessionLifecycle(session, resources)
    lifecycle.pause_or_retire("abandonment")
    try:
        marker = baseline.abandon_session(session)
    except BaseException as error:
        lifecycle.retire_failed(error, "abandonment")
        raise
    lifecycle.retire()
    return (
        f"session abandoned for {session.task_id} — no record written; evidence marked at {marker}"
    )


def _metrics_summary_line(
    session: baseline.HumanBaselineSession, *, manual_review_complete: bool
) -> str:
    steps, tools, metrics_status, _detail = session.metrics.build_summary(
        manual_review_complete=manual_review_complete
    )
    if metrics_status == baseline.MetricsStatus.REVIEWED:
        tool_text = ", ".join(tools or []) or "none"
        return (
            f"events: {session.tracker.event_count}  steps: {steps}  tools: {tool_text} (reviewed)"
        )
    return (
        f"events: {session.tracker.event_count}  "
        f"observations: {session.metrics.raw_event_count}  metrics: pending review"
    )


@app.action(id="end_session", title="End human-baseline session")
def end_session(_ctx: PluginContext, manual_review_complete: bool = False) -> str:
    """Stop the timer, hash outputs, write human-reference-record.json."""
    session = _ACTIVE[_K_SESSION]
    if session is None:
        return "no active session"
    resources: SessionResources | None = _state.RUNTIME[_state.RESOURCES_KEY]
    lifecycle = session_lifecycle.SessionLifecycle(session, resources)
    lifecycle.pause_or_retire("ending")
    record_path = lifecycle.finish_or_recover(manual_review_complete=manual_review_complete)
    lifecycle.retire()
    return "\n".join(
        [
            f"session ended for {session.task_id}",
            _metrics_summary_line(session, manual_review_complete=manual_review_complete),
            f"record written: {record_path}",
            "next: pixi run experiment pilot determinism "
            f"{session.task_id} --artifacts-dir {session.output_dir}",
            "note: task YAML human_baseline.status stays 'pending' until you review it",
        ]
    )


@app.action(id="review_session", title="Review recorded human-baseline session")
def review_session(  # noqa: CC102
    _ctx: PluginContext,
    session_dir: str,
    manual_actions: list[session_review.ReviewActionInput] | None = None,
    mark_reviewed: bool = False,
    reviewer: str = "",
    notes: str = "",
    processing_log: str = "",
    output_dir: str = "",
) -> str:
    """Audit a completed session take and emit separate reviewed artifacts."""
    try:
        result = session_review.review_session(
            session_dir,
            manual_actions=manual_actions or (),
            mark_reviewed=mark_reviewed,
            reviewer=reviewer or None,
            notes=notes or None,
            processing_log=processing_log or None,
            output_dir=output_dir or None,
        )
    except (session_review.ReviewError, ValueError) as exc:
        return f"cannot review session: {exc}"
    return session_review.format_review_summary(result)

"""Non-modal tabbed QGIS session panel (Timer + Logs) for human-baseline runs."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from qgis_sdk.ui import Button, Component, Custom, Dialog, Form, Panel, Row, Tabs, Text, on

from experiment_plugin.session import _session as baseline
from experiment_plugin.session import _state

_K_STATUS = "status_label"
_K_ELAPSED = "elapsed_label"
_K_TASK = "task_edit"
_K_PARTICIPANT = "participant_edit"
_K_TABS = "tabs"


def exception_detail(error: BaseException) -> str:
    """Format an exception (or ExceptionGroup) into a readable single-line detail."""
    if isinstance(error, BaseExceptionGroup):
        return "; ".join(exception_detail(child) for child in error.exceptions)
    return str(error)


def format_elapsed(seconds: float) -> str:
    """Format an elapsed duration as HH:MM:SS (hours may exceed 23)."""
    total = max(0, int(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _start_timer(parent: object, interval_ms: int, callback: object) -> Any:
    from qgis.PyQt.QtCore import QTimer

    timer = QTimer(parent)
    timer.timeout.connect(callback)
    timer.setInterval(interval_ms)
    timer.start()
    return timer


def _confirm_restart(parent: object) -> bool:
    from qgis.PyQt.QtWidgets import QMessageBox

    answer = QMessageBox.question(
        parent,
        "Restart session",
        "Abandon the current session?\n"
        "Evidence stays on disk and is marked abandoned;\n"
        "the human-reference-record is NOT written.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer == QMessageBox.StandardButton.Yes


def _export_session_log(parent: object, session: baseline.HumanBaselineSession) -> str:
    from qgis.PyQt.QtWidgets import QFileDialog

    text = baseline.render_log(session)
    default_name = f"{session.output_dir.name}-events.txt"
    path, _selected = QFileDialog.getSaveFileName(
        parent,
        "Export session log",
        str(Path.home() / default_name),
        "Text files (*.txt)",
    )
    if not path:
        return "export cancelled"
    try:
        Path(path).write_text(text, encoding="utf-8")
    except OSError as exc:
        return f"export failed: {exc}"
    return f"log exported to {path}"


def _timer_page(
    task_default: str, controls: dict[str, Component], label: Callable[..., Any]
) -> Panel:
    task = Text("task_id", label="Task id:", value=task_default)
    participant = Text("participant", label="Participant (optional):")
    start = Button("start_button", text="Start")
    stop = Button("stop_button", text="Stop")
    restart = Button("restart_button", text="Restart")
    controls.update(
        {
            _K_TASK: task,
            _K_PARTICIPANT: participant,
            "start_button": start,
            "stop_button": stop,
            "restart_button": restart,
        }
    )
    return Panel(
        "timer",
        label="Timer",
        children=[
            Form([task, participant]),
            Custom("status", lambda: label(_K_STATUS, "no active session")),
            Custom("elapsed", lambda: label(_K_ELAPSED, "--:--:--", elapsed=True)),
            Row("session_actions", [start, stop, restart]),
        ],
    )


def _logs_page(
    controls: dict[str, Component], label: Callable[..., Any], log_view: Callable[[], Any]
) -> Panel:
    refresh = Button("refresh_button", text="Refresh")
    export = Button("export_button", text="Export…")
    controls.update({"refresh_button": refresh, "export_button": export})
    return Panel(
        "logs",
        label="Logs",
        children=[
            Custom("log_header", lambda: label("log_header", "no session yet")),
            Custom("log_view", log_view),
            Row("log_actions", [refresh, export]),
        ],
    )


class SessionPanelDialog(Dialog):
    """Non-modal tabbed panel for the human-baseline session (Timer + Logs)."""

    title = "Human-baseline session"

    def _call_action(self, name: str, **kwargs: object) -> str:
        result, _succeeded = self._dispatch_action(name, **kwargs)
        return result

    def _dispatch_action(self, name: str, **kwargs: object) -> tuple[str, bool]:
        ctx = self.ctx
        try:
            if callable(getattr(ctx, "has", None)) and not ctx.has("actions"):
                return "no actions capability in this host (a GUI host is required)", False
            actions = ctx.actions
        except Exception as exc:
            return f"actions unavailable: {exc}", False
        handler = getattr(actions, name, None)
        if handler is None:
            return f"unknown action {name}", False
        try:
            return str(handler(**kwargs)), True
        except Exception as exc:
            return f"{name} failed: {exception_detail(exc)}", False

    @staticmethod
    def _current_session() -> baseline.HumanBaselineSession | None:
        return _state.ACTIVE[_state.SESSION_KEY] or _state.LAST[_state.SESSION_KEY]

    @on("refresh_button").clicked
    def _refresh_logs(self) -> None:
        parts = self._parts
        session = self._current_session()
        if session is None:
            parts["log_header"].setText("no session yet")
            parts["log_edit"].setPlainText("")
            return
        parts["log_header"].setText(f"{session.task_id} — {session.output_dir} ({session.status})")
        parts["log_edit"].setPlainText(baseline.render_log(session))

    def _refresh_controls(self) -> None:
        parts = self._parts
        session = _state.ACTIVE[_state.SESSION_KEY]
        active = session is not None
        parts["start_button"].setEnabled(not active)
        parts["stop_button"].setEnabled(active)
        parts["restart_button"].setEnabled(active)
        parts[_K_TASK].setEnabled(not active)
        parts[_K_PARTICIPANT].setEnabled(not active)
        if active:
            assert session is not None
            parts[_K_TASK].setText(session.task_id)
            parts[_K_PARTICIPANT].setText(session.participant_code or "")
            parts[_K_STATUS].setText(f"recording — {session.task_id}")
            return
        parts[_K_STATUS].setText("no active session")
        parts[_K_ELAPSED].setText("--:--:--")

    def _tick(self) -> None:
        session = _state.ACTIVE[_state.SESSION_KEY]
        if session is None:
            self._parts[_K_ELAPSED].setText("--:--:--")
            return
        elapsed = datetime.now(UTC) - session.started_at
        self._parts[_K_ELAPSED].setText(format_elapsed(elapsed.total_seconds()))

    def _params(self) -> tuple[str, str]:
        task_id = self._parts[_K_TASK].text().strip() or _state.DEFAULT_TASK_ID
        return task_id, self._parts[_K_PARTICIPANT].text().strip()

    def _after_change(self, result: str, fallback: str) -> None:
        self._refresh_controls()
        self._refresh_logs()
        self._tick()
        lines = result.splitlines()
        summary = lines[0] if lines else fallback
        hook_failures = [line for line in lines[1:] if line.startswith("host hook failed:")]
        self._parts[_K_STATUS].setText("\n".join([summary, *hook_failures]))

    @on("start_button").clicked
    def _on_start(self) -> None:
        task_id, participant = self._params()
        result = self._call_action(
            "start_session", task_id=task_id, base_dir="", participant_code=participant
        )
        self._after_change(result, "session started")

    @on("stop_button").clicked
    def _on_stop(self) -> None:
        frozen = self._parts[_K_ELAPSED].text()
        result = self._call_action("end_session")
        self._refresh_controls()
        self._parts[_K_ELAPSED].setText(frozen)
        self._refresh_logs()
        self._parts[_K_STATUS].setText(result.splitlines()[0] if result else "session ended")

    @on("restart_button").clicked
    def _on_restart(self) -> None:
        if not _confirm_restart(self._parts[_K_TABS]):
            self._parts[_K_STATUS].setText("restart cancelled")
            return
        task_id, participant = self._params()
        previous = _state.ACTIVE[_state.SESSION_KEY]
        result, succeeded = self._dispatch_action("abandon_session")
        if not succeeded or previous is None or previous.status != baseline.SessionStatus.ABANDONED:
            self._after_change(result, "restart failed")
            return
        result = self._call_action(
            "start_session", task_id=task_id, base_dir="", participant_code=participant
        )
        self._after_change(result, "session restarted")

    @on("export_button").clicked
    def _on_export(self) -> None:
        session = self._current_session()
        if session is None:
            self._parts[_K_STATUS].setText("no session to export")
            return
        status = _export_session_log(self._parts[_K_TABS], session)
        self._parts[_K_STATUS].setText(status)

    def _label(self, key: str, text: str, *, elapsed: bool = False) -> Any:
        from qgis.PyQt.QtWidgets import QLabel

        label = QLabel(text)
        if elapsed:
            label.setStyleSheet("font-size: 28px; font-family: monospace;")
        self._parts[key] = label
        return label

    def _log_view(self) -> Any:
        from qgis.PyQt.QtWidgets import QPlainTextEdit

        log_edit = QPlainTextEdit()
        log_edit.setObjectName("session_log")
        log_edit.setReadOnly(True)
        self._parts["log_edit"] = log_edit
        self._parts[_K_TABS] = log_edit
        for key, component in self._controls.items():
            self._parts[key] = component.widget if component.mounted else component
        clock = _start_timer(log_edit, 1000, self._tick)
        logs = _start_timer(log_edit, 2000, self._refresh_logs)
        self.ctx.scope.on_close(clock.stop)
        self.ctx.scope.on_close(logs.stop)
        self._refresh_controls()
        self._refresh_logs()
        self._tick()
        return log_edit

    def build(self) -> Tabs:
        """Describe the panel with SDK components; Qt is limited to display widgets."""
        self._parts: dict[str, Any] = {}
        self._controls: dict[str, Component] = {}
        task = str(self.initial.get("task_id") or _state.DEFAULT_TASK_ID)
        timer = _timer_page(task, self._controls, self._label)
        logs = _logs_page(self._controls, self._label, self._log_view)
        return Tabs("session_tabs", [timer, logs])

"""Coordinate session activation, retirement and failure recovery."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from qgis_sdk.core import PluginContext

from experiment_plugin.runtime.session_resources import SessionResources
from experiment_plugin.session import _session as baseline
from experiment_plugin.session import _state
from experiment_plugin.session._session_ports import ObservationSubscription


def _start_message(
    session: baseline.HumanBaselineSession, hooks: list[str], failures: list[str]
) -> str:
    lines = [
        f"session started for task {session.task_id}",
        f"output dir: {session.output_dir}",
        f"task file sha256: {baseline.sha256_file(session.task_yaml)}",
        f"fixture sha256: {baseline.sha256_file(session.fixture)}",
        f"host hooks: {', '.join(hooks) if hooks else 'none (standalone host)'}",
    ]
    lines.extend(f"host hook failed: {failure}" for failure in failures)
    lines.append("timer started; click End human-baseline session when done")
    return "\n".join(lines)


def activate_session(
    session: baseline.HumanBaselineSession,
    ctx: PluginContext,
    *,
    hooks: ObservationSubscription | None = None,
    subscribe: Callable[..., tuple[list[str], list[str]]],
) -> str:
    try:
        resources = SessionResources(session, ctx, hooks)
    except BaseException:
        session.status = "incomplete"
        raise
    _state.RUNTIME[_state.RESOURCES_KEY] = resources
    _state.ACTIVE[_state.SESSION_KEY] = session
    try:
        connected, failures = subscribe(session, resources.hooks)
        session.set_hook_status(connected, failures, processing_connected="processing" in connected)
        return _start_message(session, connected, failures)
    except BaseException as error:
        SessionLifecycle(session, resources).retire_failed(error, "starting")
        raise


class SessionLifecycle:
    """Coordinate retirement and failure recovery for one session."""

    def __init__(
        self, session: baseline.HumanBaselineSession, resources: SessionResources | None
    ) -> None:
        self.session = session
        self.resources = resources

    def retire(self) -> None:
        session, resources = self.session, self.resources
        _state.LAST[_state.SESSION_KEY] = session
        _state.ACTIVE[_state.SESSION_KEY] = None
        _state.RUNTIME[_state.RESOURCES_KEY] = None
        if resources is not None:
            resources.close()

    def retire_failed(self, error: BaseException, operation: str) -> None:
        session = self.session
        session.status = "incomplete"
        try:
            self.retire()
        except BaseException as cleanup_error:
            raise BaseExceptionGroup(
                f"{operation} and cleanup failed", [error, cleanup_error]
            ) from None

    def pause_or_retire(self, operation: str) -> None:
        resources = self.resources
        if resources is None:
            return
        try:
            resources.hooks.pause()
        except BaseException as error:
            self.retire_failed(error, operation)
            raise

    def finish_or_recover(self, *, manual_review_complete: bool) -> Path:
        session, resources = self.session, self.resources
        events_path = session.tracker.events_path
        log_size = _file_size_or_none(events_path)
        try:
            return session.finish(manual_review_complete=manual_review_complete)
        except BaseException as error:
            current_size = _file_size_or_none(events_path)
            can_resume = (
                log_size is not None
                and current_size == log_size
                and not isinstance(error, BaseExceptionGroup)
            )
            if can_resume and resources is not None:
                try:
                    resources.hooks.resume()
                except BaseException as resume_error:
                    combined = BaseExceptionGroup("ending and resume failed", [error, resume_error])
                    self.retire_failed(combined, "ending")
                    raise combined from None
            elif not can_resume:
                self.retire_failed(error, "ending")
            raise


def _file_size_or_none(path: Path) -> int | None:
    try:
        return path.stat().st_size
    except OSError:
        return None

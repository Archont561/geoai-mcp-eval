"""Unit tests for the host-facing internals of the experiment plugin."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, create_autospec, patch

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from experiment_plugin import plugin
from experiment_plugin.observation import host_observation
from experiment_plugin.runtime import session_lifecycle
from experiment_plugin.runtime.session_resources import SessionResources
from experiment_plugin.session import _session as session
from experiment_plugin.session._session_ports import ObservationSubscription
from experiment_plugin.ui import panel


@example(explicit="/explicit/dir", configured="/from/env")
@given(
    explicit=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789/-", min_size=1, max_size=30),
    configured=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789/-", min_size=1, max_size=30),
)
def test_task_dir_prefers_explicit_path_then_environment(explicit: str, configured: str) -> None:
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("EXPERIMENT_TASK_DIR", configured)
        assert plugin._task_dir(explicit) == explicit
        assert plugin._task_dir("") == configured


@example(count=host_observation.MAX_EVENTS - 1, source="host:project")
@example(count=host_observation.MAX_EVENTS, source="host:project")
@given(
    count=st.integers(min_value=0, max_value=host_observation.MAX_EVENTS * 2),
    source=st.text(min_size=1, max_size=30),
)
def test_log_capped_respects_observation_limit(count: int, source: str) -> None:
    mock_session = MagicMock()
    mock_session.tracker.event_count = count
    host_observation._log_capped(mock_session, "evt", source, key="value")
    if count < host_observation.MAX_EVENTS:
        mock_session.log.assert_called_once_with("evt", source=source, key="value")
    else:
        mock_session.log.assert_not_called()


@settings(max_examples=25)
@example(sources=[None, "note", "note"])
@given(
    sources=st.lists(st.one_of(st.none(), st.sampled_from(["note", "host:project"])), max_size=12)
)
def test_session_log_tracks_observation_sources_not_study_tools(sources: list[str | None]) -> None:
    with TemporaryDirectory() as directory:
        tmp_path = Path(directory)
        (tmp_path / "t.yaml").write_text(
            "id: demo-task-001\nfixtures:\n  input: f.geojson\n", encoding="utf-8"
        )
        (tmp_path / "f.geojson").write_text("{}", encoding="utf-8")
        sess = session.start_session("demo-task-001", tmp_path)
        for source in sources:
            sess.log("observed", source=source)
        assert sess.metrics.observation_sources == list(dict.fromkeys(x for x in sources if x))
        assert sess.metrics.raw_event_count == len(sources)
        assert sess.metrics.processing_tools() is None


@given(seconds=st.integers(min_value=-1000, max_value=200_000))
def test_format_elapsed_pads_and_clamps(seconds: int) -> None:
    formatted = panel.format_elapsed(seconds)
    parts = formatted.split(":")
    assert len(parts) == 3
    hours, minutes, secs = (int(p) for p in parts)
    assert len(parts[1]) == 2 and len(parts[2]) == 2
    assert 0 <= minutes < 60 and 0 <= secs < 60
    clamped = max(0, seconds)
    assert hours * 3600 + minutes * 60 + secs == clamped


def make_resource_parts():
    """Build fresh doubles for each generated example."""
    hooks = create_autospec(ObservationSubscription, instance=True, spec_set=True)
    hooks.pause.return_value = None
    hooks.resume.return_value = None
    hooks.close.return_value = None
    return MagicMock(name="session"), hooks, MagicMock(name="context")


@given(fail_child=st.booleans())
def test_partial_resource_initialization_closes_injected_hooks(fail_child: bool) -> None:
    sess, hooks, ctx = make_resource_parts()
    child = ctx.scope.child.return_value
    if fail_child:
        ctx.scope.child.side_effect = RuntimeError("scope failure")
    else:
        child.on_close.side_effect = RuntimeError("scope failure")
    with pytest.raises(RuntimeError, match="scope failure"):
        SessionResources(sess, ctx, hooks)
    assert hooks.close.called
    if not fail_child:
        child.close.assert_called_once()


@given(fail_subscribe=st.booleans())
def test_injected_subscription_is_retired_after_setup_failure(fail_subscribe: bool) -> None:
    sess, hooks, ctx = make_resource_parts()
    scope = ctx.scope.child.return_value
    scope.on_close.side_effect = lambda callback: setattr(scope, "callback", callback)
    scope.close.side_effect = lambda: scope.callback()

    def subscribe(active: object, subscription: object) -> tuple[list[str], list[str]]:
        assert active is sess and subscription is hooks
        if fail_subscribe:
            raise RuntimeError("subscription failed")
        return ["processing"], []

    if fail_subscribe:
        with pytest.raises(RuntimeError, match="subscription failed"):
            session_lifecycle.activate_session(sess, ctx, hooks=hooks, subscribe=subscribe)
        hooks.close.assert_called_once()
        assert plugin._ACTIVE[plugin._K_SESSION] is None
    else:
        with patch.object(session_lifecycle, "_start_message", return_value="started"):
            session_lifecycle.activate_session(sess, ctx, hooks=hooks, subscribe=subscribe)
        sess.set_hook_status.assert_called_once_with(["processing"], [], processing_connected=True)
        session_lifecycle.SessionLifecycle(
            sess, plugin._state.RUNTIME[plugin._state.RESOURCES_KEY]
        ).retire()
        hooks.close.assert_called_once()


@given(fail_pause=st.booleans())
def test_scope_cleanup_disconnects_hooks_even_if_pause_fails(fail_pause: bool) -> None:
    sess, hooks, _ctx = make_resource_parts()
    if fail_pause:
        hooks.pause.side_effect = RuntimeError("pause failed")
    resources = SessionResources(sess, None, hooks)
    if fail_pause:
        with pytest.raises(RuntimeError, match="pause failed"):
            resources.close()
    else:
        resources.close()
    hooks.close.assert_called_once()


@given(operation=st.sampled_from(["ending", "abandonment"]))
def test_failed_pause_retires_session_and_closes_resources(operation: str) -> None:
    sess, hooks, _ctx = make_resource_parts()
    hooks.pause.side_effect = RuntimeError("pause failed")
    resources = SessionResources(sess, None, hooks)
    plugin._ACTIVE[plugin._K_SESSION] = sess
    plugin._state.RUNTIME[plugin._state.RESOURCES_KEY] = resources
    with pytest.raises(BaseExceptionGroup):
        session_lifecycle.SessionLifecycle(sess, resources).pause_or_retire(operation)
    assert plugin._ACTIVE[plugin._K_SESSION] is None
    hooks.close.assert_called_once()


@given(fail_resume=st.booleans())
def test_resume_failure_after_write_error_retires_session(fail_resume: bool) -> None:
    with TemporaryDirectory() as directory:
        tmp_path = Path(directory)
        sess, hooks, _ctx = make_resource_parts()
        sess.tracker.events_path = tmp_path / "events.jsonl"
        sess.tracker.events_path.write_text("initial\n", encoding="utf-8")
        sess.finish.side_effect = OSError("write failed")
        if fail_resume:
            hooks.resume.side_effect = RuntimeError("resume failed")
        resources = SessionResources(sess, None, hooks)
        plugin._ACTIVE[plugin._K_SESSION] = sess
        plugin._state.RUNTIME[plugin._state.RESOURCES_KEY] = resources
        if fail_resume:
            with pytest.raises(BaseExceptionGroup, match="ending and resume failed"):
                session_lifecycle.SessionLifecycle(sess, resources).finish_or_recover(
                    manual_review_complete=False
                )
            assert plugin._ACTIVE[plugin._K_SESSION] is None
            hooks.close.assert_called_once()
        else:
            with pytest.raises(OSError, match="write failed"):
                session_lifecycle.SessionLifecycle(sess, resources).finish_or_recover(
                    manual_review_complete=False
                )
            assert plugin._ACTIVE[plugin._K_SESSION] is sess
            session_lifecycle.SessionLifecycle(sess, resources).retire()

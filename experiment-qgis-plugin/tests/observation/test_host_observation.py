"""Properties of host observation lifecycle boundaries."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from hypothesis import example, given
from hypothesis import strategies as st
from plugin_harness import FakeSignal

from experiment_plugin.observation import host_observation


@example(actions=["pause", "resume", "close", "close"])
@given(actions=st.lists(st.sampled_from(["pause", "resume", "close", "fire"]), max_size=40))
def test_observers_follow_pause_resume_and_close_boundaries(actions: list[str]) -> None:
    hooks = host_observation.HostHooks()
    signal = FakeSignal()
    owner = SimpleNamespace(signal=signal)
    observed: list[int] = []
    hooks.connect(owner, "signal", lambda value: observed.append(value))
    enabled, closed = True, False
    expected = []
    for index, action in enumerate(actions):
        if action == "fire":
            signal.fire(index)
            if enabled and not closed:
                expected.append(index)
        elif action == "pause":
            hooks.pause()
            enabled = False
        elif action == "resume":
            hooks.resume()
            enabled = not closed
        else:
            hooks.close()
            closed, enabled = True, False
        assert observed == expected
    hooks.close()
    hooks.close()
    assert not signal.slots
    with pytest.raises(RuntimeError, match="closed"):
        hooks.connect(owner, "signal", lambda: None)


@given(scales=st.lists(st.floats(min_value=1, max_value=1000, allow_nan=False), max_size=15))
def test_wiring_keeps_session_callbacks_and_hook_lifetimes_independent(scales: list[float]) -> None:
    first_events: list[float] = []
    second_events: list[float] = []
    first = SimpleNamespace(
        tracker=SimpleNamespace(event_count=0),
        log=lambda _event, **fields: first_events.append(fields["scale"]),
    )
    second = SimpleNamespace(
        tracker=SimpleNamespace(event_count=0),
        log=lambda _event, **fields: second_events.append(fields["scale"]),
    )
    canvas = SimpleNamespace(extentsChanged=FakeSignal(), scaleChanged=FakeSignal())
    first_hooks, second_hooks = host_observation.HostHooks(), host_observation.HostHooks()
    host_observation._HostWiring(first, first_hooks)._wire_canvas_hooks(canvas)
    host_observation._HostWiring(second, second_hooks)._wire_canvas_hooks(canvas)
    for scale in scales:
        canvas.scaleChanged.fire(scale)
    first_hooks.close()
    canvas.scaleChanged.fire(123.0)
    assert first_events == scales
    assert second_events == [*scales, 123.0]
    second_hooks.close()
    assert not canvas.scaleChanged.slots

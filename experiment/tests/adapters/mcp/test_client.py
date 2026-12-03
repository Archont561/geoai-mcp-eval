"""MCP acquisition and shutdown resource ownership."""

import asyncio
import threading
from unittest.mock import patch

import pytest
from hypothesis import given
from hypothesis import strategies as st

from experiment.adapters.mcp.client import McpToolSession


@given(fail=st.sampled_from([RuntimeError, KeyboardInterrupt]))
def test_failed_acquisition_stops_worker(fail: type[BaseException]) -> None:
    session = McpToolSession()
    entered = threading.Event()
    finished = threading.Event()

    async def blocked_session() -> None:
        session._loop = asyncio.get_running_loop()
        session._queue = asyncio.Queue()
        session._task = asyncio.current_task()
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            finished.set()

    def fail_acquisition(*, timeout: float) -> None:
        assert entered.wait(5)
        raise fail("acquisition failed")

    with (
        patch.object(session, "_serve", blocked_session),
        patch.object(session._ready, "result", side_effect=fail_acquisition),
        pytest.raises(fail, match="acquisition failed"),
    ):
        session.__enter__()
    assert finished.wait(5)
    assert session._thread is None


@given(unused=st.none())
def test_startup_failure_is_propagated_and_thread_joined(unused: None) -> None:
    session = McpToolSession()

    async def fail() -> None:
        session._ready.set_exception(RuntimeError("startup failed"))

    with patch.object(session, "_serve", fail), pytest.raises(RuntimeError, match="startup failed"):
        session.__enter__()
    assert session._thread is None


@given(interrupted=st.booleans())
def test_context_exit_requests_cancellation_only_for_base_exceptions(interrupted: bool) -> None:
    session = McpToolSession()
    error = KeyboardInterrupt("stop") if interrupted else RuntimeError("failed")
    with patch.object(session, "close") as close:
        session.__exit__(type(error), error, None)
    close.assert_called_once_with(cancel=interrupted)


@given(unused=st.none())
def test_worker_failure_unblocks_pending_requests(unused: None) -> None:
    session = McpToolSession()
    request_entered = threading.Event()
    release = threading.Event()

    async def failed_worker() -> None:
        session._loop = asyncio.get_running_loop()
        session._queue = asyncio.Queue()
        session._ready.set_result(None)
        await session._queue.get()
        request_entered.set()
        while not release.is_set():
            await asyncio.sleep(0.001)
        raise RuntimeError("transport died")

    with patch.object(session, "_serve", failed_worker), session:
        result: list[BaseException] = []

        def call() -> None:
            try:
                session.list_tool_specs()
            except BaseException as exc:
                result.append(exc)

        caller = threading.Thread(target=call)
        caller.start()
        assert request_entered.wait(5)
        release.set()
        caller.join(timeout=5)
        assert not caller.is_alive()
        assert len(result) == 1
        assert str(result[0]) == "MCP session stopped during request"
        assert str(result[0].__cause__) == "transport died"

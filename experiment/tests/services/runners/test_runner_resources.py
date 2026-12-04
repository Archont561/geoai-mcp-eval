"""Resource ownership properties for runner dependency setup."""

from unittest.mock import Mock

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from experiment.services.runners import ollama


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(fail_workspace=st.booleans())
def test_failed_dependency_setup_never_creates_owned_chat(
    monkeypatch: pytest.MonkeyPatch, sample_cell_request: object, fail_workspace: bool
) -> None:
    chat_factory = Mock()
    monkeypatch.setattr(ollama, "create_chat_gateway", chat_factory)
    target = "FilesystemCellWorkspace" if fail_workspace else "SubprocessCodeSandbox"
    monkeypatch.setattr(ollama, target, Mock(side_effect=RuntimeError("setup failed")))
    with pytest.raises(RuntimeError, match="setup failed"):
        ollama.ollama_arm_b(sample_cell_request)
    chat_factory.assert_not_called()


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(arm=st.sampled_from(["A", "B"]), cancelled=st.booleans())
def test_owned_chat_is_closed_when_trial_fails(
    monkeypatch: pytest.MonkeyPatch, sample_cell_request: object, arm: str, cancelled: bool
) -> None:
    chat = Mock()
    workspace = Mock()
    error = KeyboardInterrupt if cancelled else RuntimeError
    workspace.load_fixture.side_effect = error("fixture failed")
    workspace.resolve_fixture.side_effect = error("fixture failed")
    monkeypatch.setattr(ollama, "create_chat_gateway", Mock(return_value=chat))
    monkeypatch.setattr(ollama, "FilesystemCellWorkspace", Mock(return_value=workspace))
    runner = ollama.ollama_arm_a if arm == "A" else ollama.ollama_arm_b
    with pytest.raises(error, match="fixture failed"):
        runner(sample_cell_request)
    chat.close.assert_called_once()


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(arm=st.sampled_from(["A", "B"]), cancelled=st.booleans())
def test_injected_chat_remains_open_on_failure(
    monkeypatch: pytest.MonkeyPatch, sample_cell_request: object, arm: str, cancelled: bool
) -> None:
    from experiment.services.runners.ollama import HarnessPorts

    chat, workspace = Mock(), Mock()
    error = KeyboardInterrupt if cancelled else RuntimeError
    workspace.load_fixture.side_effect = error("fixture failed")
    workspace.resolve_fixture.side_effect = error("fixture failed")
    ports = HarnessPorts(
        chat=chat, open_tools=Mock(), sandbox=Mock(), workspace=workspace, cache=None
    )
    runner = ollama.ollama_arm_a if arm == "A" else ollama.ollama_arm_b
    with pytest.raises(error, match="fixture failed"):
        runner(sample_cell_request, ports=ports)
    chat.close.assert_not_called()

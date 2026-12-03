"""CLI entry point preserves a fresh injected context across command groups."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from typer.testing import CliRunner

from experiment.cli import app
from experiment.cli._context import CliContext


@settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(run_id=st.text(alphabet="abcdef0123456789", min_size=1, max_size=12))
def test_injected_cli_context_is_used_and_isolated(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], run_id: str
) -> None:
    first = cli_context_factory()
    second = cli_context_factory()
    first.workflow.run_preflight.return_value = (run_id, {"python": "test"}, Path("pins"))
    result = cli.invoke(app, ["env", "preflight", "--run-id", run_id], obj=first)
    assert result.exit_code == 0, result.output
    assert f"run_id={run_id}" in result.output
    first.workflow.run_preflight.assert_called_once_with(run_id)
    second.workflow.run_preflight.assert_not_called()


@settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(label=st.text(alphabet="abcxyz", min_size=1, max_size=10))
def test_nested_command_receives_injected_context(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], label: str
) -> None:
    context = cli_context_factory()
    context.qgis.qgis_versions.return_value = {"qgis": label}
    result = cli.invoke(app, ["env", "qgis", "check", "--json"], obj=context)
    assert result.exit_code == 0, result.output
    assert label in result.output
    context.qgis.qgis_versions.assert_called_once_with()


@settings(max_examples=8, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(run_id=st.text(alphabet="abcdef0123456789", min_size=1, max_size=12))
def test_injected_capabilities_across_command_groups(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], run_id: str
) -> None:
    context = cli_context_factory()
    context.tasks.list_tasks.return_value = []
    context.scoring.rescore_run.return_value = None
    context.archive.render_summary.return_value = f"summary {run_id}"
    context.workflow.run_workflow_cell.return_value = Path("trial-output")
    context.config.inspect_config.return_value = {"value": run_id}
    commands = (
        (["tasks", "ls", "--json"], 0),
        (["run", "smoke"], 0),
        (["run", "trial", "--task-id", "test", "--run-id", run_id], 0),
        (["score", "eval", "missing"], 1),
        (["archive", "summary", "--run-id", run_id], 0),
        (["env", "config", "--json"], 0),
    )
    for args, expected in commands:
        result = cli.invoke(app, args, obj=context)
        assert result.exit_code == expected, result.output
    assert context.tasks.list_tasks.call_count == 2
    assert context.workflow.run_workflow_cell.call_args.args[0].run_id == run_id
    context.scoring.rescore_run.assert_called_once()
    context.archive.render_summary.assert_called_once_with(Path("harvest"), run_id=run_id)
    context.config.inspect_config.assert_called_once_with(None)


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(label=st.text(alphabet="abcxyz", min_size=1, max_size=5))
def test_standalone_group_with_and_without_context(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], label: str
) -> None:
    from experiment.cli.env import app as env_app

    context = cli_context_factory()
    context.config.inspect_config.return_value = {"label": label}
    result = cli.invoke(env_app, ["config", "--json"], obj=context)
    assert result.exit_code == 0, result.output
    assert label in result.output
    missing = cli.invoke(env_app, ["config", "--json"])
    assert isinstance(missing.exception, RuntimeError)
    assert "CLI context is missing" in str(missing.exception)


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(args=st.sampled_from([["--help"], ["env", "--help"], ["run", "--help"]]))
def test_help_does_not_invoke_service_operations(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], args: list[str]
) -> None:
    context = cli_context_factory()
    result = cli.invoke(app, args, obj=context)
    assert result.exit_code == 0, result.output
    for service in (
        context.tasks,
        context.scoring,
        context.archive,
        context.runs,
        context.workflow,
        context.config,
        context.backend,
        context.mcp,
        context.qgis,
    ):
        assert not service.mock_calls


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(label=st.text(alphabet="abcxyz", min_size=1, max_size=5))
def test_repeated_invocations_do_not_leak_context(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], label: str
) -> None:
    first = cli_context_factory()
    second = cli_context_factory()
    first.archive.render_summary.return_value = f"first-{label}"
    second.archive.render_summary.return_value = f"second-{label}"
    one = cli.invoke(app, ["archive", "summary"], obj=first)
    two = cli.invoke(app, ["archive", "summary"], obj=second)
    assert one.exit_code == two.exit_code == 0
    assert one.output.strip() == f"first-{label}"
    assert two.output.strip() == f"second-{label}"
    first.archive.render_summary.assert_called_once()
    second.archive.render_summary.assert_called_once()


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(command=st.sampled_from([["run", "smoke"], ["env", "qgis", "check", "--json"]]))
def test_factory_initializes_context_once_at_root(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: list[str]
) -> None:
    from unittest.mock import patch

    from experiment.cli._loader import create_app

    context = cli_context_factory()
    context.tasks.list_tasks.return_value = []
    context.qgis.qgis_versions.return_value = {"qgis": "test"}
    first, second = create_app(), create_app()
    assert first is not second
    with patch("experiment.cli._wiring.build_context", return_value=context) as build:
        result = cli.invoke(first, command)
        assert result.exit_code == 0, result.output
        build.assert_called_once_with()
        build.reset_mock()
        result = cli.invoke(second, command, obj=context)
        assert result.exit_code == 0, result.output
        build.assert_not_called()


@given(group=st.sampled_from(["archive", "env", "run", "score", "tasks"]))
def test_command_groups_do_not_install_context_callbacks(group: str) -> None:
    import importlib

    module = importlib.import_module(f"experiment.cli.{group}")
    assert module.app.registered_callback is None
    if group == "env":
        assert module._qgis_app.registered_callback is None


@given(name=st.text(alphabet="abcxyz", min_size=1, max_size=8))
def test_cli_compatibility_app_is_entrypoint_app(name: str) -> None:
    import pytest

    import experiment.cli as package
    from experiment.__main__ import app as entrypoint_app

    assert package.app is entrypoint_app
    with pytest.raises(AttributeError):
        package.__getattr__(name)

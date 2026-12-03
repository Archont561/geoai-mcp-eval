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
        (["run", "check-wiring"], 0),
        (["run", "trial", "--task-id", "test", "--run-id", run_id], 0),
        (["score", "rescore", "missing"], 1),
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
@given(command=st.sampled_from([["run", "check-wiring"], ["env", "qgis", "check", "--json"]]))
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
    with patch("experiment.cli._context.build_context", return_value=context) as build:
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


@settings(max_examples=6, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(label=st.text(alphabet="abcdef", min_size=1, max_size=12))
def test_injected_output_is_used_for_human_but_not_json(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], label: str
) -> None:
    from dataclasses import replace
    from io import StringIO

    from rich.console import Console

    from experiment.cli._output import CliOutput

    stream = StringIO()
    output = CliOutput(standard=Console(file=stream, highlight=False, width=80))
    context = replace(cli_context_factory(), output=output)
    context.config.inspect_config.return_value = {"settings": {"label": label}}
    human = cli.invoke(app, ["env", "config"], obj=context)
    assert human.exit_code == 0, human.output
    assert label in stream.getvalue()
    before = stream.getvalue()
    machine = cli.invoke(app, ["env", "config", "--json"], obj=context)
    assert machine.exit_code == 0, machine.output
    assert label in machine.stdout
    assert stream.getvalue() == before


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(terminal=st.booleans())
def test_run_uses_injected_console_for_banner_progress_and_scores(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], terminal: bool
) -> None:
    from dataclasses import replace
    from io import StringIO

    from rich.console import Console

    from experiment.cli._output import CliOutput
    from experiment.services.reports import RunSummary
    from experiment.services.runners.ports import RunSpec

    stream = StringIO()
    console = Console(file=stream, highlight=False, force_terminal=terminal, width=100)
    context = replace(cli_context_factory(), output=CliOutput(standard=console))
    context.runs.parse_run_spec.return_value = RunSpec(
        arms=("A",), task_ids=None, driver="scripted", model="model", host="localhost"
    )
    context.runs.resolve_output_dir.return_value = Path("out")
    context.runs.model_label.return_value = "model"
    context.runs.run_experiment.return_value = RunSummary(
        run_id="run",
        prototype=True,
        driver="scripted",
        model="model",
        generated_at="now",
        cells=(),
        passed=0,
        total=0,
    )
    result = cli.invoke(app, ["run", "mcp"], obj=context)
    assert result.exit_code == 0, result.output
    assert "PROTOTYPE" in stream.getvalue()
    assert "0/0 trials oracle-passed" in stream.getvalue()
    context.runs.run_experiment.assert_called_once()
    assert ("\x1b[" in stream.getvalue()) is terminal


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(detail=st.text(alphabet="abc123", min_size=1, max_size=15))
def test_task_output_uses_wide_and_plain_consoles_and_errors_remain_on_stderr(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], detail: str
) -> None:
    from dataclasses import replace
    from io import StringIO

    from rich.console import Console

    from experiment.cli._output import CliOutput
    from experiment.domain.task_validation import ValidationIssue, ValidationReport

    plain, wide = StringIO(), StringIO()
    output = CliOutput(
        plain=Console(file=plain, no_color=True, highlight=False, markup=False),
        wide=Console(file=wide, highlight=False, width=120),
    )
    context = replace(cli_context_factory(), output=output)
    context.tasks.list_tasks.return_value = []
    context.tasks.validate_suite.return_value = ValidationReport(
        task_count=0,
        traps_found=frozenset(),
        issues=(ValidationIssue(path="suite", message=detail),),
    )
    listed = cli.invoke(app, ["tasks", "ls"], obj=context)
    validated = cli.invoke(app, ["tasks", "validate"], obj=context)
    assert listed.exit_code == 0 and "Benchmark tasks (0)" in wide.getvalue()
    assert validated.exit_code == 1 and f"ERROR: suite: {detail}" in plain.getvalue()
    assert "\x1b[" not in plain.getvalue()
    context.workflow.run_preflight.side_effect = RuntimeError(detail)
    error = cli.invoke(app, ["env", "preflight"], obj=context)
    assert error.exit_code == 1 and detail in error.stderr
    assert not error.stdout


@given(unused=st.booleans())
def test_production_contexts_have_independent_consoles(unused: bool) -> None:
    from experiment.cli._context import build_context

    first = build_context()
    second = build_context()
    assert first.output is not second.output
    assert first.output.standard is not second.output.standard
    assert first.output.plain is not second.output.plain
    assert first.output.wide is not second.output.wide


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(run_id=st.text(alphabet="abcdef0123456789", min_size=1, max_size=10))
def test_registered_archive_renderer_keeps_json_separate(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], run_id: str
) -> None:
    from dataclasses import replace
    from io import StringIO

    from rich.console import Console

    from experiment.cli._output import CliOutput
    from experiment.services.reports import ArchiveOverview

    stream = StringIO()
    output = CliOutput(standard=Console(file=stream, highlight=False, width=100))
    context = replace(cli_context_factory(), output=output)
    context.archive.inspect_archive.return_value = ArchiveOverview(
        run_id=run_id,
        stage="pilot",
        schema_version=1,
        model=None,
        model_digest=None,
        trial_count=0,
        task_success_count=0,
        task_success_rate=0,
        mean_predicate_score=0,
        has_summary=False,
        trials=(),
    )
    human = cli.invoke(app, ["archive", "inspect", "test.zip"], obj=context)
    assert human.exit_code == 0, human.output
    assert run_id in stream.getvalue() and "trials=0" in stream.getvalue()
    before = stream.getvalue()
    json_result = cli.invoke(app, ["archive", "inspect", "test.zip", "--json"], obj=context)
    assert json_result.exit_code == 0 and run_id in json_result.stdout
    assert stream.getvalue() == before


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(label=st.text(alphabet="abcdef0123456789", min_size=1, max_size=12))
def test_registered_task_detail_and_scores_preserve_output_channels(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], sample_task, label: str
) -> None:
    from dataclasses import replace
    from io import StringIO

    from rich.console import Console

    from experiment.cli._output import CliOutput
    from experiment.services.reports import RunSummary

    wide, standard = StringIO(), StringIO()
    context = replace(
        cli_context_factory(),
        output=CliOutput(
            wide=Console(file=wide, highlight=False, width=120),
            standard=Console(file=standard, highlight=False),
        ),
    )
    path = Path(f"{label}.yaml")
    context.tasks.get_task.return_value = (path, sample_task)
    context.scoring.load_summary.return_value = RunSummary(
        run_id=label,
        prototype=True,
        driver="scripted",
        model="model",
        generated_at="now",
        cells=(),
        passed=0,
        total=0,
    )
    task = cli.invoke(app, ["tasks", "show", sample_task.id], obj=context)
    score = cli.invoke(app, ["score", "show", "run"], obj=context)
    assert task.exit_code == score.exit_code == 0
    assert path.name in wide.getvalue() and sample_task.title in wide.getvalue()
    assert "0/0 trials oracle-passed" in standard.getvalue()
    before_wide, before_standard = wide.getvalue(), standard.getvalue()
    task_json = cli.invoke(app, ["tasks", "show", sample_task.id, "--json"], obj=context)
    score_json = cli.invoke(app, ["score", "show", "run", "--json"], obj=context)
    assert task_json.exit_code == score_json.exit_code == 0
    assert path.name in task_json.stdout and label in score_json.stdout
    assert wide.getvalue() == before_wide and standard.getvalue() == before_standard

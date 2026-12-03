"""Configuration is resolved for each CLI invocation, including help."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from typer.testing import CliRunner

from experiment.cli import app
from experiment.cli._context import CliContext
from experiment.cli._invocation_defaults import CliDefaults
from experiment.domain.config import ExperimentConfig


@settings(max_examples=6, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cache=st.booleans(), timeout=st.integers(min_value=1, max_value=999))
def test_injected_defaults_reach_nested_commands_and_help(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], cache: bool, timeout: int
) -> None:
    cfg = ExperimentConfig.model_validate(
        {"experiment": {"use_llm_cache": cache}, "qgis": {"timeout_s": timeout}}
    )
    defaults = CliDefaults(cfg, Path("suite"), Path("runs"))
    ctx = replace(cli_context_factory(), defaults=defaults)
    ctx.qgis.run_script.side_effect = RuntimeError("executed")
    result = cli.invoke(app, ["env", "qgis", "run", "script.py"], obj=ctx)
    assert str(result.exception) == "executed"
    ctx.qgis.run_script.assert_called_once_with(Path("script.py"), Path("."), timeout)
    help_result = cli.invoke(app, ["env", "qgis", "run", "--help"], obj=ctx)
    assert f"[default: {timeout}]" in help_result.output
    help_result = cli.invoke(app, ["run", "mcp", "--help"], obj=ctx)
    assert f"[default: {'cache' if cache else 'no-cache'}]" in help_result.output
    ctx.tasks.list_tasks.return_value = []
    result = cli.invoke(app, ["run", "check-wiring"], obj=ctx)
    assert result.exit_code == 0, result.output
    ctx.tasks.list_tasks.assert_called_once_with(Path("runs"))


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(timeout=st.integers(min_value=1, max_value=999))
def test_config_is_reloaded_between_invocations(
    cli: CliRunner, tmp_path: Path, timeout: int
) -> None:
    path = tmp_path / "experiment.toml"
    path.write_text(f"[qgis]\ntimeout_s = {timeout}\n", encoding="utf-8")
    env = {"EXPERIMENT_CONFIG": str(path)}
    first = cli.invoke(app, ["env", "qgis", "run", "--help"], env=env)
    assert first.exit_code == 0, first.output
    assert f"[default: {timeout}]" in first.output
    path.write_text(f"[qgis]\ntimeout_s = {timeout + 1}\n", encoding="utf-8")
    second = cli.invoke(app, ["env", "qgis", "run", "--help"], env=env)
    assert second.exit_code == 0, second.output
    assert f"[default: {timeout + 1}]" in second.output


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(command=st.sampled_from([["--help"], ["run", "mcp", "--help"], ["run", "check-wiring"]]))
def test_invalid_configuration_is_reported_for_help_and_commands(
    cli: CliRunner, tmp_path: Path, command: list[str]
) -> None:
    result = cli.invoke(app, command, env={"EXPERIMENT_CONFIG": str(tmp_path / "missing")})
    assert result.exit_code != 0
    assert "config file" in result.output and "not found" in result.output


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(value=st.integers(min_value=1, max_value=999))
def test_caller_default_map_is_respected_and_not_mutated(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], value: int
) -> None:
    defaults = {"env": {"qgis": {"run": {"timeout_s": value}}}}
    context = cli_context_factory()
    result = cli.invoke(app, ["env", "qgis", "run", "--help"], obj=context, default_map=defaults)
    assert result.exit_code == 0, result.output
    assert f"[default: {value}]" in result.output
    assert defaults == {"env": {"qgis": {"run": {"timeout_s": value}}}}


@settings(max_examples=6, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(configured=st.integers(1, 10), mapped=st.integers(11, 20), env=st.integers(21, 30))
def test_precedence_and_optional_values(
    cli: CliRunner,
    cli_context_factory: Callable[[], CliContext],
    configured: int,
    mapped: int,
    env: int,
) -> None:
    cfg = ExperimentConfig.model_validate({"experiment": {"default_repetitions": configured}})
    context = replace(cli_context_factory(), defaults=CliDefaults(cfg, Path("suite"), Path("runs")))
    context.runs.parse_run_spec.side_effect = RuntimeError("captured")
    default_map = {"run": {"mcp": {"repetitions": mapped}}}
    cases = [([], {}, configured), ([], {"default_map": default_map}, mapped)]
    cases += [([], {"default_map": default_map, "env": {"EXPERIMENT_REPETITIONS": str(env)}}, env)]
    cases += [(["--repetitions", "42"], {"env": {"EXPERIMENT_REPETITIONS": str(env)}}, 42)]
    for args, kwargs, expected in cases:
        result = cli.invoke(app, ["run", "mcp", *args], obj=context, **kwargs)
        assert str(result.exception) == "captured"
        raw = context.runs.parse_run_spec.call_args.args[0]
        assert raw.repetitions == expected
        assert raw.max_cell_tokens is None


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cache=st.booleans())
def test_standalone_group_uses_injected_defaults(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], cache: bool
) -> None:
    from experiment.cli.run import app as run_app

    cfg = ExperimentConfig.model_validate({"experiment": {"use_llm_cache": cache}})
    context = replace(cli_context_factory(), defaults=CliDefaults(cfg, Path("suite"), Path("runs")))
    context.tasks.list_tasks.return_value = []
    result = cli.invoke(run_app, ["check-wiring"], obj=context)
    assert result.exit_code == 0, result.output
    context.tasks.list_tasks.assert_called_once_with(Path("runs"))
    result = cli.invoke(run_app, ["mcp", "--help"], obj=context)
    assert f"[default: {'cache' if cache else 'no-cache'}]" in result.output


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cache=st.booleans())
def test_boolean_precedence_and_help(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], cache: bool
) -> None:
    cfg = ExperimentConfig.model_validate({"experiment": {"use_llm_cache": cache}})
    context = replace(cli_context_factory(), defaults=CliDefaults(cfg, Path("suite"), Path("runs")))
    context.runs.parse_run_spec.side_effect = RuntimeError("captured")
    env = {"EXPERIMENT_USE_LLM_CACHE": "false" if cache else "true"}
    result = cli.invoke(app, ["run", "mcp"], env=env, obj=context)
    assert str(result.exception) == "captured"
    assert context.runs.parse_run_spec.call_args.args[0].use_cache is not cache
    flag = "--cache" if cache else "--no-cache"
    result = cli.invoke(app, ["run", "mcp", flag], env=env, obj=context)
    assert str(result.exception) == "captured"
    assert context.runs.parse_run_spec.call_args.args[0].use_cache is cache
    mapping = {"run": {"mcp": {"use_cache": not cache}}}
    result = cli.invoke(app, ["run", "mcp", "--help"], obj=context, default_map=mapping)
    assert f"[default: {'no-cache' if cache else 'cache'}]" in result.output


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(command=st.sampled_from(["trial"]), cache=st.booleans())
def test_trial_keeps_its_literal_defaults(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: str, cache: bool
) -> None:
    cfg = ExperimentConfig.model_validate({"experiment": {"use_llm_cache": cache}})
    context = replace(cli_context_factory(), defaults=CliDefaults(cfg, Path("suite"), Path("runs")))
    context.workflow.run_workflow_cell.return_value = Path("output")
    result = cli.invoke(app, ["run", command, "--task-id", "example"], obj=context)
    assert result.exit_code == 0, result.output
    spec = context.workflow.run_workflow_cell.call_args.args[0]
    assert not spec.use_cache
    assert spec.stage == "smoke" and spec.enforce == "N3"


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(root_help=st.booleans())
def test_root_resolves_defaults_once(cli: CliRunner, monkeypatch, root_help: bool) -> None:
    from unittest.mock import patch

    from experiment.cli._context import build_defaults

    with patch("experiment.cli._context.build_defaults", wraps=build_defaults) as build:
        args = ["--help"] if root_help else ["env", "qgis", "run", "--help"]
        result = cli.invoke(app, args)
        assert result.exit_code == 0, result.output
        build.assert_called_once_with()


@settings(
    max_examples=6, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(missing=st.booleans(), skip=st.booleans(), poll=st.integers(1, 100))
def test_archive_and_backend_defaults_in_help(
    cli: CliRunner,
    cli_context_factory: Callable[[], CliContext],
    missing: bool,
    skip: bool,
    poll: int,
) -> None:
    import re

    cfg = ExperimentConfig.model_validate(
        {
            "archive": {"fail_on_missing": missing, "skip_oracle": skip},
            "backend_check": {"poll_timeout_s": poll},
        }
    )
    context = replace(cli_context_factory(), defaults=CliDefaults(cfg, Path("suite"), Path("runs")))
    result = cli.invoke(app, ["archive", "pack", "--help"], obj=context, env={"COLUMNS": "160"})
    compact = re.sub(r"\s+|│", "", result.output)
    assert f"[default:{'fail-on-missing' if missing else 'no-fail-on-missing'}]" in compact
    assert f"[default:{'skip-oracle' if skip else 'no-skip-oracle'}]" in compact
    result = cli.invoke(app, ["env", "backend-check", "--help"], obj=context)
    assert f"[default: {float(poll)}]" in result.output


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(command=st.sampled_from(["check-wiring"]), suffix=st.integers(1, 100))
def test_wiring_command_uses_configured_root(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: str, suffix: int
) -> None:
    context = cli_context_factory()
    run_root = Path(f"run-suite-{suffix}")
    context = replace(context, defaults=CliDefaults(ExperimentConfig(), Path("suite"), run_root))
    context.tasks.list_tasks.return_value = []
    result = cli.invoke(app, ["run", command], obj=context)
    assert result.exit_code == 0, result.output
    context.tasks.list_tasks.assert_called_once_with(run_root)


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(command=st.sampled_from(["automated"]), repetitions=st.integers(1, 20))
def test_automated_command_uses_configured_defaults(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: str, repetitions: int
) -> None:
    cfg = ExperimentConfig.model_validate({"experiment": {"default_repetitions": repetitions}})
    context = replace(cli_context_factory(), defaults=CliDefaults(cfg, Path("suite"), Path("runs")))
    context.runs.parse_run_spec.side_effect = RuntimeError("captured")
    result = cli.invoke(app, ["run", command], obj=context)
    assert str(result.exception) == "captured"
    raw = context.runs.parse_run_spec.call_args.args[0]
    assert raw.repetitions == repetitions and raw.arm == "both"


@settings(max_examples=4, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(command=st.sampled_from(["rescore"]), suffix=st.integers(1, 100))
def test_rescore_command_uses_configured_root(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: str, suffix: int
) -> None:
    context = cli_context_factory()
    task_root = Path(f"suite-{suffix}")
    context = replace(context, defaults=CliDefaults(ExperimentConfig(), task_root, Path("runs")))
    context.scoring.rescore_run.return_value = None
    result = cli.invoke(app, ["score", command, "archive.zip"], obj=context)
    assert result.exit_code == 1
    context.scoring.rescore_run.assert_called_once_with(Path("archive.zip"), task_root=task_root)


@settings(max_examples=4)
@given(token_limit=st.one_of(st.none(), st.integers(min_value=1, max_value=1000)))
def test_trial_request_preserves_stored_budget_field(token_limit: int | None) -> None:
    from experiment.services.runners.ports import TrialRequest

    assert TrialRequest.__name__ == "TrialRequest"
    assert "max_cell_tokens" in TrialRequest.model_fields
    assert TrialRequest.model_fields["max_cell_tokens"].default is None
    request = TrialRequest.model_construct(max_cell_tokens=token_limit)
    assert request.max_cell_tokens == token_limit
    assert request.model_dump()["max_cell_tokens"] == token_limit

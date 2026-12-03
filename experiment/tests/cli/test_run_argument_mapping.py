"""Run commands assemble each named option without positional coupling."""

from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from typer.testing import CliRunner

from experiment.cli import app
from experiment.cli._context import CliContext


@settings(
    max_examples=12, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    command=st.sampled_from(["mcp", "automated", "codegen"]),
    cache=st.booleans(),
    pack=st.booleans(),
)
def test_all_run_options_map_to_named_fields(
    cli: CliRunner,
    cli_context_factory: Callable[[], CliContext],
    command: str,
    cache: bool,
    pack: bool,
) -> None:
    context = cli_context_factory()
    args = [
        "run",
        command,
        "--driver",
        "ollama",
        "--model",
        "model-x",
        "--host",
        "https://host",
        "--task",
        "task-x",
        "--repetitions",
        "7",
        "--output-dir",
        "out",
        "--root",
        "suite",
        "--backend",
        "custom",
        "--max-trial-tokens",
        "456",
        "--cache-dir",
        "cache-dir",
        "--cache" if cache else "--no-cache",
    ]
    if command != "codegen":
        args += ["--enforce", "syntactic"]
    if pack:
        args += ["--pack-zip"]
    module = "all" if command == "automated" else command
    with patch(f"experiment.cli.run.{module}.execute_run") as execute:
        result = cli.invoke(app, args, obj=context)
    assert result.exit_code == 0, result.output
    options, injected = execute.call_args.args
    assert injected is context
    assert options.model_dump() == {
        "arms": {"mcp": "A", "automated": "both", "codegen": "B"}[command],
        "task": "task-x",
        "root": Path("suite"),
        "output_dir": Path("out"),
        "enforce": "none" if command == "codegen" else "syntactic",
        "repetitions": 7,
        "driver": "ollama",
        "backend": "custom",
        "model": "model-x",
        "host": "https://host",
        "max_cell_tokens": 456,
        "use_cache": cache,
        "cache_dir": Path("cache-dir"),
        "pack_zip": pack,
    }


@settings(
    max_examples=6, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(command=st.sampled_from(["mcp", "automated", "codegen"]))
def test_optional_run_arguments_remain_none(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: str
) -> None:
    context = cli_context_factory()
    module = "all" if command == "automated" else command
    with patch(f"experiment.cli.run.{module}.execute_run") as execute:
        result = cli.invoke(app, ["run", command], obj=context)
    assert result.exit_code == 0, result.output
    options = execute.call_args.args[0]
    assert options.model is None and options.host is None and options.cache_dir is None
    assert options.output_dir is None and options.max_cell_tokens is None and not options.pack_zip


@settings(
    max_examples=5, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(model=st.text(alphabet="abc123", min_size=1, max_size=8))
def test_shared_model_option_keeps_environment_precedence(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], model: str
) -> None:
    context = cli_context_factory()
    context.workflow.run_model.return_value = ("digest", "snippet", Path("pins"))
    context.workflow.run_workflow_cell.return_value = Path("trial")
    env = {"EXPERIMENT_MODEL": model}
    first = cli.invoke(app, ["env", "model"], env=env, obj=context)
    second = cli.invoke(app, ["run", "trial", "--task-id", "x"], env=env, obj=context)
    assert first.exit_code == second.exit_code == 0
    context.workflow.run_model.assert_called_once_with(model=model, run_id="")
    assert context.workflow.run_workflow_cell.call_args.args[0].model == model
    explicit = cli.invoke(app, ["env", "model", "--model", "override"], env=env, obj=context)
    assert explicit.exit_code == 0
    assert context.workflow.run_model.call_args.kwargs["model"] == "override"


@settings(
    max_examples=6, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(command=st.sampled_from(["model", "trial"]))
def test_workflow_model_defaults_match_across_invocation_paths(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], command: str
) -> None:
    from inspect import signature

    from experiment.domain.backend import DEFAULT_MODEL, DEFAULT_WORKFLOW_MODEL
    from experiment.services.workflow import WorkflowCellSpec, run_model

    context = cli_context_factory()
    context.workflow.run_model.return_value = ("digest", "snippet", Path("pins"))
    context.workflow.run_workflow_cell.return_value = Path("trial")
    args = ["env", "model"] if command == "model" else ["run", command, "--task-id", "x"]
    result = cli.invoke(app, args, env={"EXPERIMENT_MODEL": None, "MODEL": None}, obj=context)
    assert result.exit_code == 0, result.output
    selected = (
        context.workflow.run_model.call_args.kwargs["model"]
        if command == "model"
        else context.workflow.run_workflow_cell.call_args.args[0].model
    )
    assert selected == "qwen2.5:3b" == DEFAULT_WORKFLOW_MODEL
    assert WorkflowCellSpec(arm="A", task_id="x").model == selected
    assert signature(run_model).parameters["model"].default == selected
    assert selected != DEFAULT_MODEL


@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(old_model=st.text(alphabet="abc123", min_size=1, max_size=8))
def test_unprefixed_model_and_run_id_do_not_override_workflow_defaults(
    cli: CliRunner, cli_context_factory: Callable[[], CliContext], old_model: str
) -> None:
    from experiment.domain.backend import DEFAULT_WORKFLOW_MODEL

    context = cli_context_factory()
    context.workflow.run_workflow_cell.return_value = Path("trial")
    result = cli.invoke(
        app,
        ["run", "trial", "--task-id", "x"],
        obj=context,
        env={
            "EXPERIMENT_MODEL": None,
            "EXPERIMENT_RUN_ID": None,
            "MODEL": old_model,
            "RUN_ID": "old-run",
        },
    )
    assert result.exit_code == 0, result.output
    spec = context.workflow.run_workflow_cell.call_args.args[0]
    assert spec.model == DEFAULT_WORKFLOW_MODEL and spec.run_id == ""

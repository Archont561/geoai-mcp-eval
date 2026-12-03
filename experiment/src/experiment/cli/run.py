"""Paradigm-specific experiment execution commands (mcp, codegen, all, trial, smoke)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import typer
from pydantic import BaseModel, ConfigDict
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

from experiment.cli._context import CliContext, get_context
from experiment.cli._defaults import CONFIG, RUN_TASK_ROOT
from experiment.cli._presentation.scores import print_score_table
from experiment.cli._wiring import initialize_context
from experiment.domain.run import Arm
from experiment.services.archive import PackOptions
from experiment.services.runs import RunSpec, RunSpecError, RunSpecInput, RunSummary
from experiment.services.workflow import WorkflowCellSpec

app = typer.Typer(help="Execute experiment trials per paradigm or run a quick smoke probe.")
app.callback()(initialize_context)
console = Console(highlight=False)

ROOT_OPTION = typer.Option(RUN_TASK_ROOT, "--root", help="Task suite root directory")
DRIVER_OPTION = typer.Option(
    CONFIG.experiment.default_driver.value,
    "--driver",
    help="scripted (deterministic canned plan) | ollama (live LLM)",
)
MODEL_OPTION = typer.Option(
    None, "--model", envvar="EXPERIMENT_MODEL", help="Override the backend profile model tag"
)
HOST_OPTION = typer.Option(
    None, "--host", envvar="EXPERIMENT_HOST", help="Override the backend base URL"
)
BACKEND_OPTION = typer.Option(
    CONFIG.experiment.default_backend,
    "--backend",
    envvar="EXPERIMENT_BACKEND",
    help="Backend profile from experiment.toml",
)
TASK_OPTION = typer.Option("all", "--task", help="all | comma-separated task IDs")
REPETITIONS_OPTION = typer.Option(
    CONFIG.experiment.default_repetitions,
    "--repetitions",
    envvar="EXPERIMENT_REPETITIONS",
    help="Trials per condition (task, approach and enforcement level)",
)
OUTPUT_OPTION = typer.Option(None, "--output-dir", help="Output directory for run artifacts")
MAX_CELL_TOKENS_OPTION = typer.Option(
    CONFIG.runner.max_cell_tokens,
    "--max-trial-tokens",
    "--max-cell-tokens",
    help="Abort a trial if reported tokens exceed this positive integer",
)
CACHE_OPTION = typer.Option(
    CONFIG.experiment.use_llm_cache,
    "--cache/--no-cache",
    envvar="EXPERIMENT_USE_LLM_CACHE",
    help="Use or bypass the digest-keyed LLM completion cache",
)
CACHE_DIR_OPTION = typer.Option(None, "--cache-dir", help="Override LLM completion cache dir")
ENFORCE_OPTION = typer.Option(
    CONFIG.experiment.default_enforce.value,
    "--enforce",
    envvar="EXPERIMENT_ENFORCE",
    help="MCP enforcement level (none|declarative|syntactic|semantic_repair|transactional|N0..N4)",
)
PACK_ZIP_OPTION = typer.Option(
    False, "--pack-zip", help="Also pack completed run into a single RunArchive zip"
)

CELL_ARM_OPT = typer.Option("A", "--arm", envvar="EXPERIMENT_ARM", help="Experiment arm (A or B)")
CELL_TASK_OPT = typer.Option(..., "--task-id", envvar="EXPERIMENT_TASK_ID", help="Task identifier")
CELL_REP_OPT = typer.Option(1, "--repetition", envvar="EXPERIMENT_REPETITION", help="Repetition")
CELL_STAGE_OPT = typer.Option(
    "smoke", "--stage", envvar="EXPERIMENT_STAGE", help="Pipeline stage (smoke or pilot)"
)
CELL_ENFORCE_OPT = typer.Option(
    "N3", "--enforce", envvar="EXPERIMENT_ENFORCE", help="MCP enforcement depth (N1..N4)"
)
CELL_MODEL_OPT = typer.Option(
    "qwen2.5:3b", "--model", envvar=["EXPERIMENT_MODEL", "MODEL"], help="Ollama model tag"
)
CELL_RUN_ID_OPT = typer.Option(
    "", "--run-id", envvar=["EXPERIMENT_RUN_ID", "RUN_ID"], help="Run identifier"
)
CELL_CACHE_OPT = typer.Option(
    False,
    "--cache/--no-cache",
    "--use-cache/--no-cache",
    envvar="EXPERIMENT_USE_LLM_CACHE",
    help="Use local SQLite LLM completion cache",
)


class _RunOptions(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    arms: str
    task: str
    root: Path
    output_dir: Path | None
    enforce: str = "none"
    repetitions: int = 1
    driver: str
    backend: str
    model: str | None
    host: str | None
    max_cell_tokens: int | None
    use_cache: bool
    cache_dir: Path | None
    pack_zip: bool


def _run_banner(spec: RunSpec, out: Path, services: CliContext) -> Panel:
    return Panel(
        Text.assemble(
            ("driver=", "bold"),
            (spec.driver, "cyan"),
            ("  model=", "bold"),
            (services.runs.model_label(spec.driver, spec.model), "cyan"),
            ("  arms=", "bold"),
            (",".join(spec.arms), "cyan"),
            ("\nOutput: ", "bold"),
            (str(out), "magenta"),
            ("\nPROTOTYPE — pipeline verification only, not a study result.", "yellow"),
        ),
        title="experiment · run",
        border_style="blue",
    )


def _run_with_progress(root: Path, spec: RunSpec, out: Path, services: CliContext) -> RunSummary:
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        overall = progress.add_task("trials …", total=None)
        summary = services.runs.run_experiment(root, spec, out)
        progress.update(overall, description="trials done")
    return summary


def _execute_run(opts: _RunOptions, services: CliContext) -> None:
    try:
        spec = services.runs.parse_run_spec(
            RunSpecInput(
                driver=opts.driver,
                model=opts.model,
                host=opts.host,
                arm=opts.arms,
                task=opts.task,
                backend=opts.backend,
                max_cell_tokens=opts.max_cell_tokens,
                use_cache=opts.use_cache,
                cache_dir=opts.cache_dir,
                enforce=opts.enforce,
                repetitions=opts.repetitions,
            )
        )
    except RunSpecError as exc:
        raise typer.BadParameter(str(exc)) from exc
    out = services.runs.resolve_output_dir(opts.output_dir)
    console.print(_run_banner(spec, out, services))
    summary = _run_with_progress(opts.root, spec, out, services)
    print_score_table(console, summary)
    if opts.pack_zip:
        _, zip_path = services.archive.pack_archive(PackOptions(source_dir=out))
        console.print(Text(f"Archive written: {zip_path}", style="green"))
    if any(cell.status != "ok" for cell in summary.cells):
        raise typer.Exit(code=1)


_RUN_FIELDS = (
    "arms",
    "task",
    "root",
    "output_dir",
    "enforce",
    "repetitions",
    "driver",
    "backend",
    "model",
    "host",
    "max_cell_tokens",
    "use_cache",
    "cache_dir",
    "pack_zip",
)


def _register_enforced_cmd(name: str, arms: str, help_text: str) -> None:
    @app.command(name, help=help_text)
    def _cmd(  # noqa: CC102, CC108
        ctx: typer.Context,
        driver: str = DRIVER_OPTION,
        model: str | None = MODEL_OPTION,
        host: str | None = HOST_OPTION,
        task: str = TASK_OPTION,
        repetitions: int = REPETITIONS_OPTION,
        enforce: str = ENFORCE_OPTION,
        output_dir: Path | None = OUTPUT_OPTION,
        root: Path = ROOT_OPTION,
        backend: str = BACKEND_OPTION,
        max_cell_tokens: int | None = MAX_CELL_TOKENS_OPTION,
        use_cache: bool = CACHE_OPTION,
        cache_dir: Path | None = CACHE_DIR_OPTION,
        pack_zip: bool = PACK_ZIP_OPTION,
    ) -> None:
        t1 = (arms, task, root, output_dir, enforce, repetitions)
        t2 = (driver, backend, model, host)
        t3 = (max_cell_tokens, use_cache, cache_dir, pack_zip)
        _execute_run(
            _RunOptions.model_validate(dict(zip(_RUN_FIELDS, t1 + t2 + t3, strict=True))),
            get_context(ctx),
        )


_register_enforced_cmd("mcp", "A", "Run Arm A (typed MCP paradigm) trials.")
_register_enforced_cmd("all", "both", "Run all agent paradigms (typed MCP + codegen).")


@app.command("codegen")
def run_codegen(  # noqa: CC102
    ctx: typer.Context,
    driver: str = DRIVER_OPTION,
    model: str | None = MODEL_OPTION,
    host: str | None = HOST_OPTION,
    task: str = TASK_OPTION,
    repetitions: int = REPETITIONS_OPTION,
    output_dir: Path | None = OUTPUT_OPTION,
    root: Path = ROOT_OPTION,
    backend: str = BACKEND_OPTION,
    max_cell_tokens: int | None = MAX_CELL_TOKENS_OPTION,
    use_cache: bool = CACHE_OPTION,
    cache_dir: Path | None = CACHE_DIR_OPTION,
    pack_zip: bool = PACK_ZIP_OPTION,
) -> None:
    """Run Arm B (free Python/PyQGIS codegen paradigm) trials (enforcement fixed to none)."""
    t1 = ("B", task, root, output_dir, "none", repetitions)
    t2 = (driver, backend, model, host)
    t3 = (max_cell_tokens, use_cache, cache_dir, pack_zip)
    _execute_run(
        _RunOptions.model_validate(dict(zip(_RUN_FIELDS, t1 + t2 + t3, strict=True))),
        get_context(ctx),
    )


@app.command("cell", hidden=True)
@app.command("trial")
def run_cell(  # noqa: CC102
    ctx: typer.Context,
    arm: Arm = CELL_ARM_OPT,
    task_id: str = CELL_TASK_OPT,
    repetition: int = CELL_REP_OPT,
    stage: Literal["smoke", "pilot"] = CELL_STAGE_OPT,
    enforce: Literal["N1", "N2", "N3", "N4"] = CELL_ENFORCE_OPT,
    model: str = CELL_MODEL_OPT,
    run_id: str = CELL_RUN_ID_OPT,
    use_cache: bool = CELL_CACHE_OPT,
) -> None:
    """Run one trial (task, approach and repetition) for smoke or pilot stage."""
    spec = WorkflowCellSpec(
        arm=arm,
        task_id=task_id,
        repetition=repetition,
        stage=stage,
        enforce=enforce,
        model=model,
        run_id=run_id,
        use_cache=use_cache,
    )
    try:
        cell_dir = get_context(ctx).workflow.run_workflow_cell(spec)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"trial complete: arm={arm} task={task_id} rep={repetition} -> {cell_dir}")


@app.command("smoke")
def run_smoke(ctx: typer.Context, root: Path = ROOT_OPTION) -> None:
    """Fast non-agent plumbing probe verifying CLI and task suite wiring."""
    discovered = get_context(ctx).tasks.list_tasks(root)
    typer.echo(f"smoke ok: {len(discovered)} tasks ready")

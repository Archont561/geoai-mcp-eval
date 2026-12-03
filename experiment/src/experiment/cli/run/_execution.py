"""Shared paradigm-run execution."""

from __future__ import annotations

from pathlib import Path

import typer
from pydantic import BaseModel, ConfigDict
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

from experiment.cli._context import CliContext
from experiment.cli._presentation.runs import run_banner
from experiment.services.archive import PackOptions
from experiment.services.runs import RunSpec, RunSpecError, RunSpecInput, RunSummary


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


def _run_with_progress(root: Path, spec: RunSpec, out: Path, services: CliContext) -> RunSummary:
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=services.output.standard,
        transient=True,
    ) as progress:
        overall = progress.add_task("trials …", total=None)
        summary = services.runs.run_experiment(root, spec, out)
        progress.update(overall, description="trials done")
    return summary


def execute_run(opts: _RunOptions, services: CliContext) -> None:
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
    services.output.standard.print(
        run_banner(spec, out, services.runs.model_label(spec.driver, spec.model))
    )
    summary = _run_with_progress(opts.root, spec, out, services)
    services.output.print(summary)
    if opts.pack_zip:
        _, zip_path = services.archive.pack_archive(PackOptions(source_dir=out))
        services.output.standard.print(Text(f"Archive written: {zip_path}", style="green"))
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

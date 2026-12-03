"""RunArchive commands: pack, summary, inspect, and prune-ci."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from experiment.cli._context import get_context
from experiment.cli._defaults import CONFIG
from experiment.cli._presentation.archive import print_archive_overview
from experiment.cli._wiring import initialize_context
from experiment.domain.run import RunStage
from experiment.services.archive import PackOptions

app = typer.Typer(help="Pack, summarize, inspect, and prune RunArchive zip bundles.")
app.callback()(initialize_context)
console = Console(highlight=False)

HARVEST_DIR_OPT = typer.Option(
    Path("harvest"),
    "--harvest-dir",
    envvar="EXPERIMENT_HARVEST_DIR",
    help="Directory containing downloaded or local trial outputs",
)
OUTPUT_ZIP_OPT = typer.Option(
    None, "--output", envvar="EXPERIMENT_ARCHIVE_OUT", help="Output zip file path"
)
RUN_ID_OPT = typer.Option(
    "", "--run-id", envvar=["EXPERIMENT_RUN_ID", "RUN_ID"], help="Run identifier"
)
JSON_OPTION = typer.Option(False, "--json", help="Emit machine-readable JSON")
ARMS_OPT = typer.Option("A,B", "--arms", envvar="EXPERIMENT_ARMS", help="Expected arms (e.g. A,B)")
REPS_OPT = typer.Option(2, "--repetitions", envvar="EXPERIMENT_REPETITIONS", help="Repetitions")
FAIL_MISSING_OPT = typer.Option(
    CONFIG.archive.fail_on_missing,
    "--fail-on-missing/--no-fail-on-missing",
    envvar="EXPERIMENT_FAIL_ON_MISSING",
    help="Fail when expected trials are missing or executions failed",
)
SKIP_ORACLE_OPT = typer.Option(
    CONFIG.archive.skip_oracle,
    "--skip-oracle/--no-skip-oracle",
    envvar="EXPERIMENT_SKIP_ORACLE",
    help="Skip oracle determinism gate (smoke stage only)",
)
HARVEST_FLAG_OPT = typer.Option(
    True,
    "--harvest/--no-harvest",
    envvar="EXPERIMENT_RUN_HARVEST",
    help="Run harvest completeness/determinism gate before zipping",
)
STAGE_OPT = typer.Option(
    CONFIG.experiment.default_stage,
    "--stage",
    envvar="EXPERIMENT_STAGE",
    help="Run stage (preflight|smoke|pilot|study)",
)
ARCHIVE_ARG = typer.Argument(..., help="Path to experiment-run-<run_id>.zip")
KEEP_OPT = typer.Option(
    ...,
    "--keep",
    envvar="EXPERIMENT_KEEP_ARTIFACT",
    help="Artifact name to retain when pruning CI handoff artifacts",
)
GH_RUN_ID_OPT = typer.Option(
    "",
    "--gh-run-id",
    envvar="GITHUB_RUN_ID",
    help="Numeric GitHub Actions run ID (defaults to $GITHUB_RUN_ID)",
)


def _emit_pack_report(run_id: str, stage: str, trial_count: int, zip_path: Path) -> None:
    payload = {
        "run_id": run_id,
        "stage": stage,
        "trial_count": trial_count,
        "archive_path": str(zip_path),
    }
    typer.echo(json.dumps(payload, indent=2, sort_keys=True))


@app.command()
def pack(  # noqa: CC101, CC102
    ctx: typer.Context,
    harvest_dir: Path = HARVEST_DIR_OPT,
    output: Path | None = OUTPUT_ZIP_OPT,
    run_id: str = RUN_ID_OPT,
    arms: str = ARMS_OPT,
    repetitions: int = REPS_OPT,
    fail_on_missing: bool = FAIL_MISSING_OPT,
    skip_oracle: bool = SKIP_ORACLE_OPT,
    run_harvest: bool = HARVEST_FLAG_OPT,
    stage: RunStage = STAGE_OPT,
) -> None:
    """Merge trial outputs into one validated RunArchive zip and render summary."""
    parsed_arms = tuple(p.strip() for p in arms.split(",") if p.strip()) or ("A", "B")
    opts = PackOptions(
        source_dir=harvest_dir,
        output_zip=output,
        run_id=run_id,
        stage=stage,
        arms=parsed_arms,
        repetitions=repetitions,
        fail_on_missing=fail_on_missing,
        skip_oracle=skip_oracle,
        run_harvest=run_harvest,
    )
    try:
        run, zip_path = get_context(ctx).archive.pack_archive(opts)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    _emit_pack_report(run.run_id, run.stage, len(run.trials), zip_path)


@app.command()
def summary(
    ctx: typer.Context, harvest_dir: Path = HARVEST_DIR_OPT, run_id: str = RUN_ID_OPT
) -> None:
    """Render Markdown summary from a RunArchive zip or harvest directory."""
    markdown = get_context(ctx).archive.render_summary(harvest_dir, run_id=run_id)
    typer.echo(markdown)


@app.command()
def inspect(
    ctx: typer.Context, archive_path: Path = ARCHIVE_ARG, as_json: bool = JSON_OPTION
) -> None:
    """Validate RunArchive integrity and print a Rich overview of trials and scores."""
    overview = get_context(ctx).archive.inspect_archive(archive_path)
    if as_json:
        typer.echo(json.dumps(overview.to_dict(), indent=2, sort_keys=True))
        return
    print_archive_overview(console, overview)


@app.command("prune-ci")
def prune_ci(ctx: typer.Context, keep: str = KEEP_OPT, gh_run_id: str = GH_RUN_ID_OPT) -> None:
    """Delete intermediate GitHub Actions artifacts for the current run except KEEP."""
    try:
        deleted = get_context(ctx).archive.prune_ci_artifacts(keep, run_id=gh_run_id)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(json.dumps({"kept": keep, "deleted": deleted}, indent=2))

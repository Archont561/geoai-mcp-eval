"""Command option declarations."""

from pathlib import Path

import typer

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
    None,
    "--fail-on-missing/--no-fail-on-missing",
    envvar="EXPERIMENT_FAIL_ON_MISSING",
    help="Fail when expected trials are missing or executions failed",
)

SKIP_ORACLE_OPT = typer.Option(
    None,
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
    None,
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

"""CLI command for prune ci."""

from __future__ import annotations

import json

import typer

from experiment.cli._context import get_context
from experiment.cli.archive._options import (
    GH_RUN_ID_OPT,
    KEEP_OPT,
)


def prune_ci(ctx: typer.Context, keep: str = KEEP_OPT, gh_run_id: str = GH_RUN_ID_OPT) -> None:
    """Delete intermediate GitHub Actions artifacts for the current run except KEEP."""
    try:
        deleted = get_context(ctx).archive.prune_ci_artifacts(keep, run_id=gh_run_id)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(json.dumps({"kept": keep, "deleted": deleted}, indent=2))

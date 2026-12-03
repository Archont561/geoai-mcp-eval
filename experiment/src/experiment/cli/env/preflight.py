"""CLI command for preflight."""

from __future__ import annotations

import typer

from experiment.cli._context import get_context
from experiment.cli.env._options import (
    RUN_ID_OPT,
)


def preflight(ctx: typer.Context, run_id: str = RUN_ID_OPT) -> None:
    """Validate the pilot task suite and pin the run environment."""
    try:
        rid, pins, pins_path = get_context(ctx).workflow.run_preflight(run_id)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"run_id={rid}")
    for key, value in pins.items():
        typer.echo(f"{key}={value}")
    typer.echo(f"env-pins written to {pins_path}")
    typer.echo(f"RUN_ID={rid}")

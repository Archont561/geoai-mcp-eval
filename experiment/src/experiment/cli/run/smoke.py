"""CLI smoke run command."""

from __future__ import annotations

from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.run._options import (
    ROOT_OPTION,
)


def run_smoke(ctx: typer.Context, root: Path = ROOT_OPTION) -> None:
    """Fast non-agent plumbing probe verifying CLI and task suite wiring."""
    discovered = get_context(ctx).tasks.list_tasks(root)
    typer.echo(f"smoke ok: {len(discovered)} tasks ready")

"""CLI command for show."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.text import Text

from experiment.cli._context import get_context
from experiment.cli.score._options import (
    JSON_OPTION,
    TARGET_ARG,
)
from experiment.services.scoring import SummaryNotFoundError


def show(ctx: typer.Context, target: Path = TARGET_ARG, as_json: bool = JSON_OPTION) -> None:
    """Display stored oracle scores from a run directory or RunArchive zip."""
    try:
        summary = get_context(ctx).scoring.load_summary(target)
    except SummaryNotFoundError as exc:
        get_context(ctx).output.standard.print(Text(f"missing {exc}", style="red"))
        raise typer.Exit(code=1) from None
    if as_json:
        typer.echo(json.dumps(summary.to_dict(), indent=2, sort_keys=True))
        return
    get_context(ctx).output.print(summary)

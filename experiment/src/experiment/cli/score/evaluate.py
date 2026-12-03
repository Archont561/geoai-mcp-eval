"""CLI command for evaluate."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.text import Text

from experiment.cli._context import get_context
from experiment.cli.score._options import (
    JSON_OPTION,
    ROOT_OPTION,
    TARGET_ARG,
)


def evaluate(
    ctx: typer.Context,
    target: Path = TARGET_ARG,
    root: Path = ROOT_OPTION,
    as_json: bool = JSON_OPTION,
) -> None:
    """Re-score every trial in TARGET (run directory or zip archive) against the oracle."""
    summary = get_context(ctx).scoring.rescore_run(target, task_root=root)
    if summary is None:
        get_context(ctx).output.standard.print(Text(f"no trials under {target}", style="red"))
        raise typer.Exit(code=1)
    if as_json:
        typer.echo(json.dumps(summary.to_dict(), indent=2, sort_keys=True))
        return
    get_context(ctx).output.print(summary)

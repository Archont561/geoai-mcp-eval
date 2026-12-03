"""CLI command for inspect."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.archive._options import (
    ARCHIVE_ARG,
    JSON_OPTION,
)


def inspect(
    ctx: typer.Context, archive_path: Path = ARCHIVE_ARG, as_json: bool = JSON_OPTION
) -> None:
    """Validate RunArchive integrity and print a Rich overview of trials and scores."""
    overview = get_context(ctx).archive.inspect_archive(archive_path)
    if as_json:
        typer.echo(json.dumps(overview.to_dict(), indent=2, sort_keys=True))
        return
    get_context(ctx).output.print(overview)

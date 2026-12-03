"""CLI command for summary."""

from __future__ import annotations

from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.archive._options import (
    HARVEST_DIR_OPT,
    RUN_ID_OPT,
)


def summary(
    ctx: typer.Context, harvest_dir: Path = HARVEST_DIR_OPT, run_id: str = RUN_ID_OPT
) -> None:
    """Render Markdown summary from a RunArchive zip or harvest directory."""
    markdown = get_context(ctx).archive.render_summary(harvest_dir, run_id=run_id)
    typer.echo(markdown)

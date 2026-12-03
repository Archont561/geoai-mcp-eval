"""CLI command for qgis check."""

from __future__ import annotations

import json

import typer

from experiment.cli._context import get_context
from experiment.cli._presentation.environment import (
    print_qgis_unavailable,
    print_qgis_versions,
)
from experiment.cli.env._options import (
    JSON_OPTION,
)


def qgis_check(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Report PyQGIS availability and versions; exit 3 when unavailable."""
    versions = get_context(ctx).qgis.qgis_versions()
    if as_json:
        typer.echo(json.dumps({"available": versions is not None, "versions": versions}, indent=2))
        if versions is None:
            raise typer.Exit(code=3)
        return
    if versions is None:
        print_qgis_unavailable(get_context(ctx).output.standard)
        raise typer.Exit(code=3)
    print_qgis_versions(get_context(ctx).output.standard, versions)

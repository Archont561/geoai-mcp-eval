"""CLI command for mcp ops."""

from __future__ import annotations

import json

import typer

from experiment.cli._context import get_context
from experiment.cli._presentation.environment import (
    print_mcp_ops,
)
from experiment.cli.env._options import (
    JSON_OPTION,
)


def mcp_ops(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """List the Arm A typed GIS operation catalogue."""
    ops = get_context(ctx).mcp.list_operations()
    if as_json:
        payload = [{"name": name, "summary": summary} for name, summary in ops]
        typer.echo(json.dumps(payload, indent=2))
        return
    print_mcp_ops(get_context(ctx).output.standard, ops)

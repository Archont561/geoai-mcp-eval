"""CLI command for mcp selftest."""

from __future__ import annotations

import asyncio
import json

import typer

from experiment.cli._context import get_context
from experiment.cli._presentation.environment import (
    print_mcp_selftest,
)
from experiment.cli.env._options import (
    JSON_OPTION,
)


def mcp_selftest(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Exercise the Arm A stdio MCP server against the shipped topology fixture."""
    rows = asyncio.run(get_context(ctx).mcp.selftest_rows())
    if as_json:
        payload = [{"step": step, "result": res, "detail": detail} for step, res, detail in rows]
        typer.echo(json.dumps(payload, indent=2))
        return
    print_mcp_selftest(get_context(ctx).output.standard, rows)

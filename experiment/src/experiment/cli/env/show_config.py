"""CLI command for show config."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli._presentation.environment import (
    print_config,
)
from experiment.cli.env._options import (
    CONFIG_OPT,
    JSON_OPTION,
)
from experiment.services.config import ConfigError


def show_config(
    ctx: typer.Context,
    config_file: Path | None = CONFIG_OPT,
    as_json: bool = JSON_OPTION,
) -> None:
    """Inspect effective experiment.toml configuration (secret values are never printed)."""
    try:
        snapshot = get_context(ctx).config.inspect_config(config_file)
    except ConfigError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc
    if as_json:
        typer.echo(json.dumps(snapshot, indent=2, sort_keys=True))
        return
    print_config(get_context(ctx).output.standard, snapshot)

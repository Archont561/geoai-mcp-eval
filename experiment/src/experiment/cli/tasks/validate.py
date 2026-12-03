"""CLI command for validate."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.text import Text

from experiment.cli._context import get_context
from experiment.cli.tasks._options import (
    JSON_OPTION,
    ROOT_OPTION,
)


def validate(ctx: typer.Context, root: Path = ROOT_OPTION, as_json: bool = JSON_OPTION) -> None:
    """Validate task schemas, fixtures, oracle types, and required trap coverage."""
    report = get_context(ctx).tasks.validate_suite(root)
    if as_json:
        payload = {
            "passed": report.passed,
            "task_count": report.task_count,
            "traps_found": sorted(report.traps_found),
            "issues": [str(issue) for issue in report.issues],
        }
        typer.echo(json.dumps(payload, indent=2, sort_keys=True))
        if not report.passed:
            raise typer.Exit(code=1)
        return
    if report.passed:
        get_context(ctx).output.plain.print(
            Text(
                f"Task suite valid: {report.task_count} tasks; pilot traps covered: "
                f"{', '.join(sorted(report.traps_found))}"
            )
        )
        return
    for issue in report.issues:
        get_context(ctx).output.plain.print(Text(f"ERROR: {issue}"))
    raise typer.Exit(code=1)

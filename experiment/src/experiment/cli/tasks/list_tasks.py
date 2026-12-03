"""CLI command for list tasks."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli._presentation.tasks import TaskListView
from experiment.cli.tasks._helpers import task_json_rows
from experiment.cli.tasks._options import (
    JSON_OPTION,
    ROOT_OPTION,
)


def list_tasks(  # noqa: CC108
    ctx: typer.Context, root: Path = ROOT_OPTION, as_json: bool = JSON_OPTION
) -> None:
    """List all tasks in the suite with family, tier, expressibility, and traps."""
    suite_tasks = get_context(ctx).tasks.list_tasks(root)
    if as_json:
        typer.echo(json.dumps(task_json_rows(suite_tasks), indent=2))
        return
    get_context(ctx).output.print(TaskListView(suite_tasks))

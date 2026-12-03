"""CLI command for show."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli._presentation.tasks import TaskDetailView
from experiment.cli.tasks._helpers import task_detail_payload
from experiment.cli.tasks._options import (
    JSON_OPTION,
    ROOT_OPTION,
    TASK_ID_ARG,
)
from experiment.services.tasks import TaskNotFoundError


def show(
    ctx: typer.Context,
    task_id: str = TASK_ID_ARG,
    root: Path = ROOT_OPTION,
    as_json: bool = JSON_OPTION,
) -> None:
    """Display detailed metadata, prompt, fixtures, and assertions for one task."""
    try:
        path, task = get_context(ctx).tasks.get_task(task_id, root)
    except TaskNotFoundError as exc:
        raise typer.BadParameter(f"unknown task ID: {task_id}") from exc
    if as_json:
        typer.echo(json.dumps(task_detail_payload(path, task), indent=2, sort_keys=True))
        return
    get_context(ctx).output.print(TaskDetailView(path, task))

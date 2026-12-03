"""CLI command for determinism."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.score._options import (
    ARTIFACTS_OPTION,
    ROOT_OPTION,
    TASK_ID_ARG,
)
from experiment.services.tasks import TaskNotFoundError


def determinism(
    ctx: typer.Context,
    task_id: str = TASK_ID_ARG,
    artifacts_dir: Path = ARTIFACTS_OPTION,
    root: Path = ROOT_OPTION,
) -> None:
    """Run the task oracle three times against fixed artifacts and emit JSON."""
    try:
        task_path, _ = get_context(ctx).tasks.get_task(task_id, root)
    except TaskNotFoundError as exc:
        raise typer.BadParameter(f"unknown task ID: {task_id}") from exc
    report = get_context(ctx).scoring.run_determinism_gate(task_path, artifacts_dir)
    typer.echo(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    if not report.passed:
        raise typer.Exit(code=1)

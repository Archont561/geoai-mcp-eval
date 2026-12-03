"""Benchmark task commands: list, inspect, and validate the task suite."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.text import Text

from experiment.cli._context import get_context
from experiment.cli._defaults import TASK_SUITE_ROOT
from experiment.cli._presentation.tasks import print_task_detail, print_tasks
from experiment.cli._wiring import initialize_context
from experiment.services.tasks import TaskNotFoundError

app = typer.Typer(help="List, inspect, and validate benchmark tasks.")
app.callback()(initialize_context)
console = Console(no_color=True, highlight=False, markup=False)
rich_console = Console(highlight=False, width=120)

ROOT_OPTION = typer.Option(TASK_SUITE_ROOT, "--root", help="Task suite root directory")
JSON_OPTION = typer.Option(False, "--json", help="Emit machine-readable JSON")
TASK_ID_ARG = typer.Argument(..., help="Task identifier (e.g. analysis-de9im-001)")


def _task_json_rows(suite_tasks: list) -> list[dict]:
    return [
        {
            "id": task.id,
            "family": task.family,
            "tier": task.difficulty_rubric.tier,
            "expressible": task.difficulty_rubric.expressible,
            "contamination": task.provenance.contamination,
            "assertions": len(task.oracle.assertions),
            "required_traps": list(task.required_traps),
        }
        for task in suite_tasks
    ]


@app.command("ls")
def list_tasks(  # noqa: CC108
    ctx: typer.Context, root: Path = ROOT_OPTION, as_json: bool = JSON_OPTION
) -> None:
    """List all tasks in the suite with family, tier, expressibility, and traps."""
    suite_tasks = get_context(ctx).tasks.list_tasks(root)
    if as_json:
        typer.echo(json.dumps(_task_json_rows(suite_tasks), indent=2))
        return
    print_tasks(rich_console, suite_tasks)


def _task_detail_payload(path: Path, task: object) -> dict[str, object]:
    return {
        "file": path.name,
        "id": task.id,
        "title": task.title,
        "family": task.family,
        "tier": task.difficulty_rubric.tier,
        "expressible": task.difficulty_rubric.expressible,
        "contamination": task.provenance.contamination,
        "fixture_input": task.fixture_input,
        "required_traps": list(task.required_traps),
        "human_baseline_status": task.human_baseline.status,
        "prompt": task.prompt,
        "assertions": [dict(a) for a in task.oracle.assertions],
    }


@app.command()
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
        typer.echo(json.dumps(_task_detail_payload(path, task), indent=2, sort_keys=True))
        return
    print_task_detail(rich_console, path, task)


@app.command()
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
        console.print(
            Text(
                f"Task suite valid: {report.task_count} tasks; pilot traps covered: "
                f"{', '.join(sorted(report.traps_found))}"
            )
        )
        return
    for issue in report.issues:
        console.print(Text(f"ERROR: {issue}"))
    raise typer.Exit(code=1)

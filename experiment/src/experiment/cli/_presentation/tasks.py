"""Human-readable task presentation."""

from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from experiment.domain.task import Task


def print_tasks(console: Console, suite_tasks: list[Task]) -> None:
    """Display task metadata as a terminal table."""
    table = Table(title=f"Benchmark tasks ({len(suite_tasks)})", header_style="bold cyan")
    table.add_column("id", no_wrap=True)
    for col in ("family", "tier", "expressible", "contamination", "assertions", "traps"):
        table.add_column(col)
    for task in suite_tasks:
        table.add_row(
            task.id,
            task.family,
            str(task.difficulty_rubric.tier),
            task.difficulty_rubric.expressible,
            task.provenance.contamination,
            str(len(task.oracle.assertions)),
            ", ".join(task.required_traps) or "—",
        )
    console.print(table)


def print_task_detail(console: Console, path: Path, task: Task) -> None:
    """Display one task's prompt, metadata and oracle assertions."""
    assertion_lines = "\n".join(
        f"  - {a.get('id', '?')} ({a.get('type', '?')})" for a in task.oracle.assertions
    )
    body = Text(
        f"File: {path.name}\n"
        f"Title: {task.title}\n"
        f"Family: {task.family} | Tier: {task.difficulty_rubric.tier} | "
        f"Expressible: {task.difficulty_rubric.expressible}\n"
        f"Contamination: {task.provenance.contamination} | "
        f"Fixture: {task.fixture_input}\n"
        f"Traps: {', '.join(task.required_traps) or 'none'}\n"
        f"Human baseline: {task.human_baseline.status}\n\n"
        f"Prompt:\n{task.prompt}\n\n"
        f"Oracle assertions ({len(task.oracle.assertions)}):\n{assertion_lines}"
    )
    console.print(Panel(body, title=task.id, border_style="cyan"))

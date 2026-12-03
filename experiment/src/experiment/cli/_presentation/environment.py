"""Terminal presentation for environment and infrastructure checks."""

import json
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from experiment.services.qgis import SandboxRunResult


def print_config(console: Console, snapshot: dict[str, Any]) -> None:
    table = Table(title="Effective experiment.toml configuration")
    table.add_column("Section", style="cyan")
    table.add_column("Settings")
    for section, payload in snapshot.items():
        table.add_row(section, json.dumps(payload, sort_keys=True))
    console.print(table)


def print_mcp_ops(console: Console, ops: tuple[tuple[str, str], ...]) -> None:
    table = Table(title="Prototype GIS MCP operations", header_style="bold cyan")
    table.add_column("tool", style="green")
    table.add_column("summary")
    for name, summary in ops:
        table.add_row(name, summary)
    console.print(table)
    console.print(
        Text(
            f"{len(ops)} ops — prototype catalogue, not frozen.",
            style="dim",
        )
    )


def print_mcp_selftest(console: Console, rows: list[tuple[str, str, str]]) -> None:
    table = Table(title="MCP stdio self-test", header_style="bold cyan")
    for col in ("step", "result", "detail"):
        table.add_column(col)
    for step, result, detail in rows:
        table.add_row(step, result, detail)
    console.print(table)


def print_qgis_versions(console: Console, versions: dict[str, str]) -> None:
    lines = Text()
    for key, value in versions.items():
        lines.append(f"{key:>8}  ", style="bold")
        lines.append(value + "\n")
    console.print(Panel(lines, title="PyQGIS sandbox — available", border_style="green"))


def print_qgis_completed(console: Console, completed: SandboxRunResult) -> None:
    console.print(
        Panel(Text(completed.stdout[-8000:] or "(no stdout)"), title="stdout", border_style="green")
    )
    if completed.stderr.strip():
        console.print(
            Panel(Text(completed.stderr[-4000:], style="red"), title="stderr", border_style="red")
        )


def _qgis_remediation() -> str:
    return "\n".join(
        [
            "PyQGIS is not importable from this interpreter.",
            "The sandbox is the pixi `sandbox` feature (linux-64):",
            "it ships qgis 4.2, ollama, qgis-sdk from conda-forge.",
            "",
            '  pixi run -e sandbox python -c "import qgis.core; print(qgis.core.QGIS_VERSION)"',
            "",
            "or:  pixi shell -e sandbox   then re-run `env qgis check`.",
            "In CI: ./.github/actions/setup with input environment: sandbox.",
        ]
    )


def print_qgis_unavailable(console: Console) -> None:
    console.print(
        Panel(
            Text(_qgis_remediation(), style="yellow"),
            title="PyQGIS unavailable",
            border_style="yellow",
        )
    )


def print_qgis_running(console: Console, script: Path, artifacts_dir: Path, timeout_s: int) -> None:
    console.print(
        Panel(
            Text(f"{script}\ncwd={artifacts_dir}\ntimeout={timeout_s}s", style="bold"),
            title="PyQGIS sandbox — running",
            border_style="blue",
        )
    )

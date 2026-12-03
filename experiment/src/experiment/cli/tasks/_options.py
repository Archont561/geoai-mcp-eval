"""Command option declarations."""

import typer

ROOT_OPTION = typer.Option(None, "--root", help="Task suite root directory")

JSON_OPTION = typer.Option(False, "--json", help="Emit machine-readable JSON")

TASK_ID_ARG = typer.Argument(..., help="Task identifier (e.g. analysis-de9im-001)")

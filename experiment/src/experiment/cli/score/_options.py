"""Command option declarations."""

import typer

ROOT_OPTION = typer.Option(None, "--root", help="Task suite root directory")

JSON_OPTION = typer.Option(False, "--json", help="Emit machine-readable JSON")

TARGET_ARG = typer.Argument(..., help="Run directory or RunArchive .zip file")

TASK_ID_ARG = typer.Argument(..., help="Task identifier")

ARTIFACTS_OPTION = typer.Option(..., "--artifacts-dir", help="Trial directory to evaluate")

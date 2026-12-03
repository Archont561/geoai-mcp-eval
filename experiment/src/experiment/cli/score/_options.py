"""Command option declarations."""

import typer

from experiment.cli._common_options import JSON_OPTION as JSON_OPTION
from experiment.cli._common_options import TASK_ROOT_OPTION as ROOT_OPTION

TARGET_ARG = typer.Argument(..., help="Run directory or RunArchive .zip file")

TASK_ID_ARG = typer.Argument(..., help="Task identifier")

ARTIFACTS_OPTION = typer.Option(..., "--artifacts-dir", help="Trial directory to evaluate")

__all__ = ["ROOT_OPTION"]

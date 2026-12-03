"""Command option declarations."""

import typer

from experiment.cli._common_options import JSON_OPTION as JSON_OPTION
from experiment.cli._common_options import TASK_ROOT_OPTION as ROOT_OPTION

TASK_ID_ARG = typer.Argument(..., help="Task identifier (e.g. analysis-de9im-001)")

__all__ = ["ROOT_OPTION"]

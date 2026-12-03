"""Score command group."""

from experiment.cli.score._app import app
from experiment.cli.score._options import (
    ARTIFACTS_OPTION,
    JSON_OPTION,
    ROOT_OPTION,
    TARGET_ARG,
    TASK_ID_ARG,
)
from experiment.cli.score.determinism import determinism
from experiment.cli.score.evaluate import evaluate
from experiment.cli.score.show import show

__all__ = [
    "app",
    "ROOT_OPTION",
    "JSON_OPTION",
    "TARGET_ARG",
    "TASK_ID_ARG",
    "ARTIFACTS_OPTION",
    "evaluate",
    "determinism",
    "show",
]

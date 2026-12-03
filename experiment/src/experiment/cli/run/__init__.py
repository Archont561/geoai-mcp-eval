"""Experiment run command group."""

from experiment.cli.run._app import app
from experiment.cli.run._options import (
    BACKEND_OPTION,
    CACHE_DIR_OPTION,
    CACHE_OPTION,
    CELL_ARM_OPT,
    CELL_CACHE_OPT,
    CELL_ENFORCE_OPT,
    CELL_MODEL_OPT,
    CELL_REP_OPT,
    CELL_RUN_ID_OPT,
    CELL_STAGE_OPT,
    CELL_TASK_OPT,
    DRIVER_OPTION,
    ENFORCE_OPTION,
    HOST_OPTION,
    MAX_CELL_TOKENS_OPTION,
    MODEL_OPTION,
    OUTPUT_OPTION,
    PACK_ZIP_OPTION,
    REPETITIONS_OPTION,
    ROOT_OPTION,
    TASK_OPTION,
)
from experiment.cli.run.all import run_all
from experiment.cli.run.codegen import run_codegen
from experiment.cli.run.mcp import run_mcp
from experiment.cli.run.smoke import run_smoke
from experiment.cli.run.trial import run_trial

__all__ = [
    "app",
    "ROOT_OPTION",
    "DRIVER_OPTION",
    "MODEL_OPTION",
    "HOST_OPTION",
    "BACKEND_OPTION",
    "TASK_OPTION",
    "REPETITIONS_OPTION",
    "OUTPUT_OPTION",
    "MAX_CELL_TOKENS_OPTION",
    "CACHE_OPTION",
    "CACHE_DIR_OPTION",
    "ENFORCE_OPTION",
    "PACK_ZIP_OPTION",
    "CELL_ARM_OPT",
    "CELL_TASK_OPT",
    "CELL_REP_OPT",
    "CELL_STAGE_OPT",
    "CELL_ENFORCE_OPT",
    "CELL_MODEL_OPT",
    "CELL_RUN_ID_OPT",
    "CELL_CACHE_OPT",
    "run_mcp",
    "run_all",
    "run_codegen",
    "run_trial",
    "run_smoke",
]

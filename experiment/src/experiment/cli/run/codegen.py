"""CLI codegen run command."""

from __future__ import annotations

from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.run._execution import _RUN_FIELDS, _RunOptions, execute_run
from experiment.cli.run._options import (
    BACKEND_OPTION,
    CACHE_DIR_OPTION,
    CACHE_OPTION,
    DRIVER_OPTION,
    HOST_OPTION,
    MAX_CELL_TOKENS_OPTION,
    MODEL_OPTION,
    OUTPUT_OPTION,
    PACK_ZIP_OPTION,
    REPETITIONS_OPTION,
    ROOT_OPTION,
    TASK_OPTION,
)


def run_codegen(  # noqa: CC102
    ctx: typer.Context,
    driver: str = DRIVER_OPTION,
    model: str | None = MODEL_OPTION,
    host: str | None = HOST_OPTION,
    task: str = TASK_OPTION,
    repetitions: int = REPETITIONS_OPTION,
    output_dir: Path | None = OUTPUT_OPTION,
    root: Path = ROOT_OPTION,
    backend: str = BACKEND_OPTION,
    max_cell_tokens: int | None = MAX_CELL_TOKENS_OPTION,
    use_cache: bool = CACHE_OPTION,
    cache_dir: Path | None = CACHE_DIR_OPTION,
    pack_zip: bool = PACK_ZIP_OPTION,
) -> None:
    """Run Arm B (free Python/PyQGIS codegen paradigm) trials (enforcement fixed to none)."""
    t1 = ("B", task, root, output_dir, "none", repetitions)
    t2 = (driver, backend, model, host)
    t3 = (max_cell_tokens, use_cache, cache_dir, pack_zip)
    execute_run(
        _RunOptions.model_validate(dict(zip(_RUN_FIELDS, t1 + t2 + t3, strict=True))),
        get_context(ctx),
    )

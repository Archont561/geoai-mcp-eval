"""CLI trial run command."""

from __future__ import annotations

from typing import Literal

import typer

from experiment.cli._context import get_context
from experiment.cli.run._options import (
    CELL_ARM_OPT,
    CELL_CACHE_OPT,
    CELL_ENFORCE_OPT,
    CELL_MODEL_OPT,
    CELL_REP_OPT,
    CELL_RUN_ID_OPT,
    CELL_STAGE_OPT,
    CELL_TASK_OPT,
)
from experiment.domain.run import Arm
from experiment.services.workflow import WorkflowCellSpec


def run_trial(  # noqa: CC102
    ctx: typer.Context,
    arm: Arm = CELL_ARM_OPT,
    task_id: str = CELL_TASK_OPT,
    repetition: int = CELL_REP_OPT,
    stage: Literal["smoke", "pilot"] = CELL_STAGE_OPT,
    enforce: Literal["N1", "N2", "N3", "N4"] = CELL_ENFORCE_OPT,
    model: str = CELL_MODEL_OPT,
    run_id: str = CELL_RUN_ID_OPT,
    use_cache: bool = CELL_CACHE_OPT,
) -> None:
    """Run one trial (task, approach and repetition) for smoke or pilot stage."""
    spec = WorkflowCellSpec(
        arm=arm,
        task_id=task_id,
        repetition=repetition,
        stage=stage,
        enforce=enforce,
        model=model,
        run_id=run_id,
        use_cache=use_cache,
    )
    try:
        cell_dir = get_context(ctx).workflow.run_workflow_cell(spec)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"trial complete: arm={arm} task={task_id} rep={repetition} -> {cell_dir}")

"""CLI command for pack."""

from __future__ import annotations

from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.archive._helpers import emit_pack_report
from experiment.cli.archive._options import (
    ARMS_OPT,
    FAIL_MISSING_OPT,
    HARVEST_DIR_OPT,
    HARVEST_FLAG_OPT,
    OUTPUT_ZIP_OPT,
    REPS_OPT,
    RUN_ID_OPT,
    SKIP_ORACLE_OPT,
    STAGE_OPT,
)
from experiment.domain.run import RunStage
from experiment.services.archive import PackOptions


def pack(  # noqa: CC101, CC102
    ctx: typer.Context,
    harvest_dir: Path = HARVEST_DIR_OPT,
    output: Path | None = OUTPUT_ZIP_OPT,
    run_id: str = RUN_ID_OPT,
    arms: str = ARMS_OPT,
    repetitions: int = REPS_OPT,
    fail_on_missing: bool = FAIL_MISSING_OPT,
    skip_oracle: bool = SKIP_ORACLE_OPT,
    run_harvest: bool = HARVEST_FLAG_OPT,
    stage: RunStage = STAGE_OPT,
) -> None:
    """Merge trial outputs into one validated RunArchive zip and render summary."""
    parsed_arms = tuple(p.strip() for p in arms.split(",") if p.strip()) or ("A", "B")
    opts = PackOptions(
        source_dir=harvest_dir,
        output_zip=output,
        run_id=run_id,
        stage=stage,
        arms=parsed_arms,
        repetitions=repetitions,
        fail_on_missing=fail_on_missing,
        skip_oracle=skip_oracle,
        run_harvest=run_harvest,
    )
    try:
        run, zip_path = get_context(ctx).archive.pack_archive(opts)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    emit_pack_report(run.run_id, run.stage, len(run.trials), zip_path)

"""Helpers for command output."""

from __future__ import annotations

import json
from pathlib import Path

import typer


def emit_pack_report(run_id: str, stage: str, trial_count: int, zip_path: Path) -> None:
    payload = {
        "run_id": run_id,
        "stage": stage,
        "trial_count": trial_count,
        "archive_path": str(zip_path),
    }
    typer.echo(json.dumps(payload, indent=2, sort_keys=True))

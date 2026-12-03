"""CLI command for qgis run."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.text import Text

from experiment.cli._context import get_context
from experiment.cli._presentation.environment import (
    print_qgis_completed,
    print_qgis_running,
    print_qgis_unavailable,
)
from experiment.cli.env._options import (
    ARTIFACTS_DIR_OPTION,
    SCRIPT_ARG,
    TIMEOUT_OPTION,
)
from experiment.services.qgis import (
    QgisUnavailableError,
    SandboxTimeoutError,
    ScriptNotFoundError,
)


def qgis_run(
    ctx: typer.Context,
    script: Path = SCRIPT_ARG,
    artifacts_dir: Path = ARTIFACTS_DIR_OPTION,
    timeout_s: int = TIMEOUT_OPTION,
) -> None:
    """Run SCRIPT with python -I and a minimal env (QT_QPA_PLATFORM=offscreen, no secrets)."""
    try:
        get_context(ctx).qgis.prepare_script(script, artifacts_dir)
    except ScriptNotFoundError:
        get_context(ctx).output.standard.print(Text(f"missing script: {script}", style="red"))
        raise typer.Exit(code=2) from None
    except QgisUnavailableError:
        print_qgis_unavailable(get_context(ctx).output.standard)
        raise typer.Exit(code=3) from None
    print_qgis_running(get_context(ctx).output.standard, script, artifacts_dir, timeout_s)
    try:
        completed = get_context(ctx).qgis.run_script(script, artifacts_dir, timeout_s)
    except SandboxTimeoutError:
        get_context(ctx).output.standard.print(
            Text(f"script timed out after {timeout_s}s", style="red")
        )
        raise typer.Exit(code=4) from None
    print_qgis_completed(get_context(ctx).output.standard, completed)
    if completed.returncode != 0:
        raise typer.Exit(code=completed.returncode)

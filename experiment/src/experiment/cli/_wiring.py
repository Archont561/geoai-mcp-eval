"""Compose the default CLI services without opening external resources."""

import typer

from experiment.cli._context import CliContext
from experiment.services import (
    archive,
    backend_check,
    config,
    mcp_selftest,
    qgis,
    runs,
    scoring,
    tasks,
    workflow,
)


def build_context() -> CliContext:
    """Return the production services for one invocation."""
    return CliContext(
        tasks=tasks,
        scoring=scoring,
        archive=archive,
        runs=runs,
        workflow=workflow,
        config=config,
        backend=backend_check,
        mcp=mcp_selftest,
        qgis=qgis,
    )


def initialize_context(ctx: typer.Context) -> None:
    """Preserve an injected context or compose one for a standalone invocation."""
    if ctx.obj is None:
        ctx.obj = build_context()
    elif not isinstance(ctx.obj, CliContext):
        raise typer.BadParameter("expected a CliContext", param_hint="context")

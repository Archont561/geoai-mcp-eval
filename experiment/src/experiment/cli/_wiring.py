"""Compose the default CLI services without opening external resources."""

import typer
from typer import _click as click

from experiment.cli._context import CliContext
from experiment.cli._invocation_defaults import CliDefaults, merge_default_maps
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
        defaults=build_defaults(),
    )


def build_defaults() -> CliDefaults:
    """Resolve the defaults once for a CLI invocation."""
    return CliDefaults(config.get_config(), tasks.default_task_root(), runs.default_task_root())


def initialize_context(ctx: typer.Context) -> None:
    """Preserve an injected context or compose one for a root invocation."""
    if ctx.meta.get("experiment.context_initialized"):
        return
    if ctx.obj is None:
        try:
            ctx.obj = build_context()
        except config.ConfigError as exc:
            raise click.ClickException(str(exc)) from exc
    elif not isinstance(ctx.obj, CliContext):
        raise typer.BadParameter("expected a CliContext", param_hint="context")
    ctx.default_map = merge_default_maps(ctx.obj.defaults.as_default_map(), ctx.default_map or {})
    ctx.meta["experiment.context_initialized"] = True

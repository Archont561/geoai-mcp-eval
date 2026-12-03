"""CLI command for model."""

from __future__ import annotations

import typer

from experiment.cli._context import get_context
from experiment.cli.env._options import (
    MODEL_OPT,
    RUN_ID_OPT,
)


def model(ctx: typer.Context, model: str = MODEL_OPT, run_id: str = RUN_ID_OPT) -> None:
    """Start Ollama, pull the pinned model, and record its digest."""
    try:
        digest, snippet, run_dir = get_context(ctx).workflow.run_model(model=model, run_id=run_id)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"model={model}")
    typer.echo(f"digest={digest}")
    typer.echo(f"smoke_response={snippet}")
    typer.echo(f"artifacts written to {run_dir}")

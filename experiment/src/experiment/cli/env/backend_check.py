"""CLI command for backend check."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from experiment.cli._context import get_context
from experiment.cli.env._backend_codes import backend_check_exit_code
from experiment.cli.env._options import (
    BACKEND_OPT,
    CONTROL_PATH_OPT,
    EXPECTED_DIGEST_OPT,
    HOST_OPT,
    OPT_MODEL_OPT,
    POLL_TIMEOUT_OPT,
    SSH_HOST_OPT,
)
from experiment.services.backend_check import BackendCheckConfig, BackendCheckError


def backend_check(  # noqa: CC102
    ctx: typer.Context,
    backend: str = BACKEND_OPT,
    ssh_host: str | None = SSH_HOST_OPT,
    control_path: Path | None = CONTROL_PATH_OPT,
    expected_digest: str | None = EXPECTED_DIGEST_OPT,
    model: str | None = OPT_MODEL_OPT,
    host: str | None = HOST_OPT,
    poll_timeout_s: float = POLL_TIMEOUT_OPT,
) -> None:
    """Verify remote-ollama SSH tunnel, poll /v1/models digest, and run one tiny completion."""
    cfg = BackendCheckConfig(
        backend=backend,
        ssh_host=ssh_host,
        control_path=control_path,
        expected_digest=expected_digest,
        model=model,
        host=host,
        poll_timeout_s=poll_timeout_s,
    )
    try:
        result = get_context(ctx).backend.run_backend_check(cfg)
    except BackendCheckError as exc:
        typer.echo(f"ERROR [{exc.kind}]: {exc.detail}", err=True)
        typer.echo(f"HINT: {exc.hint}", err=True)
        raise typer.Exit(code=backend_check_exit_code(exc.kind)) from exc
    get_context(ctx).backend.emit_github_outputs(result)
    typer.echo(json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True))

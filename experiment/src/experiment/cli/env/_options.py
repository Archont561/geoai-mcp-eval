"""Environment command options."""

from pathlib import Path

import typer

RUN_ID_OPT = typer.Option(
    "", "--run-id", envvar=["EXPERIMENT_RUN_ID", "RUN_ID"], help="Run identifier"
)

MODEL_OPT = typer.Option(
    "qwen2.5:3b", "--model", envvar=["EXPERIMENT_MODEL", "MODEL"], help="Ollama model tag"
)

BACKEND_OPT = typer.Option(
    "remote-ollama",
    "--backend",
    envvar="EXPERIMENT_BACKEND",
    help="Backend profile from experiment.toml",
)

SSH_HOST_OPT = typer.Option(
    None, "--ssh-host", envvar="OLLAMA_SSH_HOST", help="SSH host for ControlMaster tunnel"
)

CONTROL_PATH_OPT = typer.Option(
    None, "--control-path", envvar="OLLAMA_CONTROL_PATH", help="SSH ControlMaster socket path"
)

EXPECTED_DIGEST_OPT = typer.Option(
    None, "--expected-digest", envvar="EXPERIMENT_EXPECTED_DIGEST", help="Expected model digest"
)

OPT_MODEL_OPT = typer.Option(
    None, "--model", envvar=["EXPERIMENT_MODEL", "MODEL"], help="Optional model override"
)

HOST_OPT = typer.Option(
    None, "--host", envvar=["EXPERIMENT_HOST", "OLLAMA_HOST"], help="Optional base_url override"
)

POLL_TIMEOUT_OPT = typer.Option(
    None,
    "--poll-timeout-s",
    envvar="EXPERIMENT_POLL_TIMEOUT_S",
    help="Digest poll timeout (s)",
)

CONFIG_OPT = typer.Option(
    None, "--config", envvar="EXPERIMENT_CONFIG", help="Path to experiment.toml"
)

JSON_OPTION = typer.Option(False, "--json", help="Emit machine-readable JSON")

SCRIPT_ARG = typer.Argument(..., help="PyQGIS script to run in the scrubbed sandbox")

ARTIFACTS_DIR_OPTION = typer.Option(Path("."), "--artifacts-dir", help="cwd for the script")

TIMEOUT_OPTION = typer.Option(None, "--timeout", help="Wall-clock timeout in seconds")

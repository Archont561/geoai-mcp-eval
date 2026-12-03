"""Option declarations with identical meaning across command groups."""

import typer

JSON_OPTION = typer.Option(False, "--json", help="Emit machine-readable JSON")
TASK_ROOT_OPTION = typer.Option(None, "--root", help="Task suite root directory")
RUN_ID_OPT = typer.Option(
    "", "--run-id", envvar=["EXPERIMENT_RUN_ID", "RUN_ID"], help="Run identifier"
)
MODEL_OPT = typer.Option(
    "qwen2.5:3b", "--model", envvar=["EXPERIMENT_MODEL", "MODEL"], help="Ollama model tag"
)

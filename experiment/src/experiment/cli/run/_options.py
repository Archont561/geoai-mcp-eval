"""Run command option declarations."""

import typer

ROOT_OPTION = typer.Option(None, "--root", help="Task suite root directory")

DRIVER_OPTION = typer.Option(
    None,
    "--driver",
    help="scripted (deterministic canned plan) | ollama (live LLM)",
)

MODEL_OPTION = typer.Option(
    None, "--model", envvar="EXPERIMENT_MODEL", help="Override the backend profile model tag"
)

HOST_OPTION = typer.Option(
    None, "--host", envvar="EXPERIMENT_HOST", help="Override the backend base URL"
)

BACKEND_OPTION = typer.Option(
    None,
    "--backend",
    envvar="EXPERIMENT_BACKEND",
    help="Backend profile from experiment.toml",
)

TASK_OPTION = typer.Option("all", "--task", help="all | comma-separated task IDs")

REPETITIONS_OPTION = typer.Option(
    None,
    "--repetitions",
    envvar="EXPERIMENT_REPETITIONS",
    help="Trials per condition (task, approach and enforcement level)",
)

OUTPUT_OPTION = typer.Option(None, "--output-dir", help="Output directory for run artifacts")

MAX_CELL_TOKENS_OPTION = typer.Option(
    None,
    "--max-trial-tokens",
    "--max-cell-tokens",
    help="Abort a trial if reported tokens exceed this positive integer",
)

CACHE_OPTION = typer.Option(
    None,
    "--cache/--no-cache",
    envvar="EXPERIMENT_USE_LLM_CACHE",
    help="Use or bypass the digest-keyed LLM completion cache",
)

CACHE_DIR_OPTION = typer.Option(None, "--cache-dir", help="Override LLM completion cache dir")

ENFORCE_OPTION = typer.Option(
    None,
    "--enforce",
    envvar="EXPERIMENT_ENFORCE",
    help="MCP enforcement level (none|declarative|syntactic|semantic_repair|transactional|N0..N4)",
)

PACK_ZIP_OPTION = typer.Option(
    False, "--pack-zip", help="Also pack completed run into a single RunArchive zip"
)

CELL_ARM_OPT = typer.Option("A", "--arm", envvar="EXPERIMENT_ARM", help="Experiment arm (A or B)")

CELL_TASK_OPT = typer.Option(..., "--task-id", envvar="EXPERIMENT_TASK_ID", help="Task identifier")

CELL_REP_OPT = typer.Option(1, "--repetition", envvar="EXPERIMENT_REPETITION", help="Repetition")

CELL_STAGE_OPT = typer.Option(
    "smoke", "--stage", envvar="EXPERIMENT_STAGE", help="Pipeline stage (smoke or pilot)"
)

CELL_ENFORCE_OPT = typer.Option(
    "N3", "--enforce", envvar="EXPERIMENT_ENFORCE", help="MCP enforcement depth (N1..N4)"
)

CELL_MODEL_OPT = typer.Option(
    "qwen2.5:3b", "--model", envvar=["EXPERIMENT_MODEL", "MODEL"], help="Ollama model tag"
)

CELL_RUN_ID_OPT = typer.Option(
    "", "--run-id", envvar=["EXPERIMENT_RUN_ID", "RUN_ID"], help="Run identifier"
)

CELL_CACHE_OPT = typer.Option(
    False,
    "--cache/--no-cache",
    "--use-cache/--no-cache",
    envvar="EXPERIMENT_USE_LLM_CACHE",
    help="Use local SQLite LLM completion cache",
)

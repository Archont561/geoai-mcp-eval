"""Check the package import contracts declared in pyproject.toml."""

from __future__ import annotations

import ast
from pathlib import Path

from tasknest import ToolContext, tool

# Both source roots are on PYTHONPATH for the check, so import-linter can resolve
# the packages it analyses the same way the test run does.
SOURCE_ROOTS = ["experiment/src", "experiment-qgis-plugin"]


# Import-linter enforces module dependencies, not individual imported names.
# Command modules may use service value and error types but not implementations.
_CLI_SERVICE_TYPES = {
    "experiment.services.archive": {"PackOptions"},
    "experiment.services.backend_check": {
        "BackendCheckConfig",
        "BackendCheckError",
        "BackendCheckResult",
    },
    "experiment.services.config": {"ConfigError"},
    "experiment.services.qgis": {
        "QgisUnavailableError",
        "SandboxRunResult",
        "SandboxTimeoutError",
        "ScriptNotFoundError",
    },
    "experiment.services.runs": {"RunSpec", "RunSpecError", "RunSpecInput", "RunSummary"},
    "experiment.services.scoring": {"SummaryNotFoundError"},
    "experiment.services.tasks": {"TaskNotFoundError"},
    "experiment.services.workflow": {"WorkflowCellSpec"},
    "experiment.services.reports": {"ArchiveOverview", "RunSummary"},
    "experiment.services.archive_support.archive_workflow": {"PackOptions"},
    "experiment.services.run_support.run_spec": {"RunSpecInput"},
    "experiment.services.runners.ports": {"RunSpec"},
    "experiment.services.workflow_support.workflow_pilot": {"WorkflowCellSpec"},
}


def _is_service_module(name: str) -> bool:
    return name == "experiment.services" or name.startswith("experiment.services.")


def _from_import_violations(node: ast.ImportFrom) -> list[str]:
    module = node.module or ""
    if (node.level == 0 and module == "experiment") or (node.level >= 2 and not module):
        return [alias.name for alias in node.names if alias.name == "services"]
    if node.level >= 2 and (module == "services" or module.startswith("services.")):
        return [f"relative import: {module}"]
    if node.level == 0 and _is_service_module(module):
        allowed = _CLI_SERVICE_TYPES.get(module, set())
        return [f"{module}.{alias.name}" for alias in node.names if alias.name not in allowed]
    return []


def cli_service_import_violations(source: str) -> list[str]:
    """Find static service imports other than approved DTOs and exceptions."""
    violations = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            violations.extend(alias.name for alias in node.names if _is_service_module(alias.name))
        elif isinstance(node, ast.ImportFrom):
            violations.extend(_from_import_violations(node))
    return violations


def check_cli_service_imports(root: Path) -> None:
    """Reject service implementation imports outside the CLI composition modules."""
    cli = root / "experiment" / "src" / "experiment" / "cli"
    violations = []
    for path in cli.rglob("*.py"):
        if path.relative_to(cli).as_posix() in {"_context.py"}:
            continue
        for name in cli_service_import_violations(path.read_text(encoding="utf-8")):
            violations.append(f"{path.relative_to(root)}: {name}")
    if violations:
        raise ValueError("CLI imports service implementations:\n" + "\n".join(violations))


def cli_command_context_violations(source: str) -> list[str]:
    """Command handlers may import the context accessor, not composition functions."""
    violations = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            violations.extend(
                alias.name for alias in node.names if alias.name == "experiment.cli._context"
            )
        elif isinstance(node, ast.ImportFrom):
            if node.module == "experiment.cli._context" or (
                node.level and node.module == "_context"
            ):
                violations.extend(alias.name for alias in node.names if alias.name != "get_context")
            elif node.module == "experiment.cli" or (node.level and node.module is None):
                violations.extend(alias.name for alias in node.names if alias.name == "_context")
    return violations


def check_cli_command_context_imports(cli: Path) -> None:
    """Enforce the root-only composition boundary for individual command files."""
    violations = []
    for group in ("archive", "env", "run", "score", "tasks"):
        for path in (cli / group).rglob("*.py"):
            if not path.name.startswith("_"):
                for name in cli_command_context_violations(path.read_text(encoding="utf-8")):
                    violations.append(f"{path.relative_to(cli)}: {name}")
    if violations:
        raise ValueError("Command modules import context composition: " + ", ".join(violations))


def cli_command_file_violations(cli: Path) -> list[str]:
    """Require one public command handler per non-private command module."""
    violations = []
    for group in ("archive", "env", "run", "score", "tasks"):
        for path in (cli / group).rglob("*.py"):
            if path.name.startswith("_"):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            handlers = [
                node
                for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and not node.name.startswith("_")
            ]
            if len(handlers) != 1:
                violations.append(str(path.relative_to(cli)))
    return violations


@tool(
    marks=["lint"],
    description="Verify the layer boundaries with import-linter.",
)
def architecture(ctx: ToolContext) -> None:
    """Verify the layer boundaries with import-linter."""
    env = {"PYTHONPATH": ":".join(SOURCE_ROOTS)}
    ctx.run(["lint-imports", "--no-cache"], env=env)
    check_cli_service_imports(ctx.repo_root)
    cli = ctx.repo_root / "experiment/src/experiment/cli"
    check_cli_command_context_imports(cli)
    violations = cli_command_file_violations(cli)
    if violations:
        raise ValueError("Command modules must contain one handler: " + ", ".join(violations))

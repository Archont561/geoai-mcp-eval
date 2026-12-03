"""Typed per-invocation CLI dependencies and composition."""

from __future__ import annotations

from collections.abc import Coroutine
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import typer
from typer import _click as click

from experiment.cli._invocation_defaults import CliDefaults, merge_default_maps
from experiment.cli._output import CliOutput
from experiment.domain.backend import DEFAULT_WORKFLOW_MODEL
from experiment.domain.run import ExperimentRun
from experiment.domain.task import Task
from experiment.domain.task_validation import ValidationReport
from experiment.oracle import DeterminismReport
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
from experiment.services.archive_support.archive_workflow import PackOptions
from experiment.services.backend_check import BackendCheckConfig, BackendCheckResult
from experiment.services.qgis import SandboxRunResult
from experiment.services.reports import ArchiveOverview, RunSummary
from experiment.services.run_support.run_spec import RunSpecInput
from experiment.services.runners.ports import RunSpec
from experiment.services.workflow_support.workflow_pilot import WorkflowCellSpec


class TasksService(Protocol):
    """Task discovery and validation needed by CLI commands."""

    def list_tasks(self, root: Path | None = None) -> list[Task]:
        """List tasks."""

    def get_task(self, task_id: str, root: Path | None = None) -> tuple[Path, Task]:
        """Get task."""

    def validate_suite(self, root: Path | None = None) -> ValidationReport:
        """Validate suite."""


class ScoringService(Protocol):
    """Oracle operations needed by CLI commands."""

    def rescore_run(self, run_dir: Path, task_root: Path | None = None) -> RunSummary | None:
        """Rescore run."""

    def run_determinism_gate(self, task_path: Path, artifacts_dir: Path) -> DeterminismReport:
        """Run determinism gate."""

    def load_summary(self, run_dir: Path) -> RunSummary:
        """Load summary."""


class ArchiveService(Protocol):
    def pack_archive(self, opts: PackOptions) -> tuple[ExperimentRun, Path]:
        """Pack archive."""

    def inspect_archive(self, archive_path: Path) -> ArchiveOverview:
        """Inspect archive."""

    def render_summary(self, target: Path, run_id: str = "") -> str:
        """Render summary."""

    def prune_ci_artifacts(self, keep_name: str, run_id: str = "") -> list[str]:
        """Prune ci artifacts."""


class RunService(Protocol):
    def parse_run_spec(self, raw: RunSpecInput) -> RunSpec:
        """Parse run spec."""

    def run_experiment(self, task_root: Path, spec: RunSpec, output_root: Path) -> RunSummary:
        """Run experiment."""

    def model_label(self, driver: str, model: str) -> str:
        """Model label."""

    def resolve_output_dir(self, output_dir: Path | None) -> Path:
        """Resolve output dir."""


class WorkflowService(Protocol):
    def run_preflight(self, run_id: str = "") -> tuple[str, dict[str, str], Path]:
        """Run preflight."""

    def run_model(
        self, model: str = DEFAULT_WORKFLOW_MODEL, run_id: str = ""
    ) -> tuple[str, str, Path]:
        """Run model."""

    def run_workflow_cell(self, spec: WorkflowCellSpec) -> Path:
        """Run workflow cell."""


class ConfigService(Protocol):
    def inspect_config(self, path: Path | None = None) -> dict[str, Any]:
        """Inspect config."""


class BackendService(Protocol):
    def run_backend_check(self, cfg: BackendCheckConfig) -> BackendCheckResult:
        """Run backend check."""

    def emit_github_outputs(self, result: BackendCheckResult) -> None:
        """Emit github outputs."""


class McpService(Protocol):
    def list_operations(self) -> tuple[tuple[str, str], ...]:
        """List operations."""

    def selftest_rows(self) -> Coroutine[Any, Any, list[tuple[str, str, str]]]:
        """Selftest rows."""


class QgisService(Protocol):
    def qgis_versions(self) -> dict[str, str] | None:
        """Qgis versions."""

    def prepare_script(self, script: Path, artifacts_dir: Path) -> None:
        """Prepare script."""

    def run_script(self, script: Path, artifacts_dir: Path, timeout_s: int) -> SandboxRunResult:
        """Run script."""


@dataclass(frozen=True)
class CliContext:
    """Capabilities scoped to a single invocation."""

    tasks: TasksService
    scoring: ScoringService
    archive: ArchiveService
    runs: RunService
    workflow: WorkflowService
    config: ConfigService
    backend: BackendService
    mcp: McpService
    qgis: QgisService
    defaults: CliDefaults
    output: CliOutput = field(default_factory=CliOutput)


def get_context(ctx: typer.Context) -> CliContext:
    """Find the root invocation's typed context from any nested command."""
    context = ctx.find_object(CliContext)
    if context is None:
        raise RuntimeError("CLI context is missing; invoke commands through the root application")
    return context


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

"""Prepare and execute experiment runs and their individual trials.

Runners live in :mod:`experiment.services.runners`; trial I/O plumbing lives in
:mod:`experiment.adapters.runtime.harness_io`. These runs verify the pipeline, not study
results: outputs stay under --output-dir and retain their ``prototype`` label.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from experiment.adapters import paths
from experiment.adapters.providers import backends
from experiment.adapters.runtime.harness_io import (
    TASK_ROOT,
    append_transcript,
    cell_dir,
    model_label,
    resolve_output_dir,
)
from experiment.adapters.storage import run_store
from experiment.adapters.tasks.task_repository import discover_task_files, load_task
from experiment.domain.run import EnforcementLevel, TrialKey, TrialMeasurement
from experiment.domain.task import Task
from experiment.services.measurement import TrialMeasurementOptions, measure_trial
from experiment.services.reports import RunSummary
from experiment.services.run_support.run_spec import (
    RunSpecError,
    RunSpecInput,
    parse_enforce,
    parse_run_spec,
)
from experiment.services.run_support.run_workflow import CellSelection, execute_run, run_one_cell
from experiment.services.run_support.run_workflow import RunContext as _RunContext
from experiment.services.run_support.trial_workflow import TrialEconomics
from experiment.services.run_support.trial_workflow import run_trial as execute_trial
from experiment.services.runners import ollama as drivers
from experiment.services.runners import scripted
from experiment.services.runners.ports import CellRequest, RunSpec, TrialRequest
from experiment.services.scoring import score_cell

__all__ = [
    "TASK_ROOT",
    "default_task_root",
    "CellRequest",
    "TrialRequest",
    "RunSpec",
    "RunSpecError",
    "RunSpecInput",
    "RunSummary",
    "discover_tasks",
    "model_label",
    "parse_run_spec",
    "resolve_output_dir",
    "run_cell",
    "run_trial",
    "run_experiment",
]


def default_task_root() -> Path:
    """Resolve the task root for a new run invocation."""
    return paths.tasks_root()


def discover_tasks(root: Path) -> list[Path]:
    """The committed task YAML paths (excludes schema-v1.json)."""
    return discover_task_files(root)


_DRIVER_DISPATCH = {
    ("scripted", "A"): scripted.scripted_arm_a,
    ("scripted", "B"): scripted.scripted_arm_b,
    ("ollama", "A"): drivers.ollama_arm_a,
    ("ollama", "B"): drivers.ollama_arm_b,
}


class _TrialOperations:
    def time(self) -> float:
        import time

        return time.time()

    def driver(self, request: CellRequest):
        return _DRIVER_DISPATCH.get((request.driver, request.arm))

    def append_transcript(self, cell: Path, record: dict[str, Any]) -> None:
        append_transcript(cell, record)

    def score(self, task_path: Path, cell: Path) -> dict[str, Any]:
        return score_cell(task_path, cell)

    def measure(
        self, task_path: Path, cell: Path, key: TrialKey, economics: TrialEconomics
    ) -> TrialMeasurement:
        opts = TrialMeasurementOptions(wall_seconds=economics.wall_s, token_usage=economics.usage)
        return measure_trial(task_path, cell, key=key, options=opts)

    def enforcement(self, value: str) -> EnforcementLevel:
        return parse_enforce(value)

    def write(self, path: Path, document: dict[str, Any]) -> None:
        run_store.write_json(path, document)

    def model_label(self, driver: str, model: str) -> str:
        return model_label(driver, model)


def run_cell(req: CellRequest) -> dict[str, Any]:
    return execute_trial(req, _TrialOperations())


# Existing callers and integrations may continue using ``run_cell``.
run_trial = run_cell


def _resolve_run_digest(spec: RunSpec) -> str | None:
    if spec.driver != "ollama" or not spec.use_cache:
        return None
    profile = spec.profile or backends.fallback_profile(spec.host, spec.model)
    session = backends.build_session(profile)
    try:
        return backends.resolve_model_digest(session, profile)
    finally:
        session.close()


class _DefaultRunOperations:
    """Bridge the run workflow to the current task and trial implementation."""

    def __init__(self, ctx: _RunContext) -> None:
        self.ctx = ctx

    def now(self) -> datetime:
        return datetime.now(UTC)

    def write(self, path: Path, document: dict[str, Any]) -> None:
        run_store.write_json(path, document)

    def model_label(self, driver: str, model: str) -> str:
        return model_label(driver, model)

    def discover_tasks(self, root: Path) -> list[Path]:
        return discover_tasks(root)

    def load_task(self, path: Path) -> Task:
        return load_task(path)

    def cell_dir(self, root: Path, task_id: str, arm: str, rep: int) -> Path:
        return cell_dir(root, task_id, arm, rep)

    def append_transcript(self, cell: Path, record: dict[str, Any]) -> None:
        append_transcript(cell, record)

    def execute_cell(self, request: CellRequest) -> dict[str, Any]:
        return run_cell(request)

    def run_trial(self, path: Path, entry: Task, paradigm: str, rep: int) -> dict[str, Any]:
        selection = CellSelection(task_path=path, task=entry, arm=paradigm, repetition=rep)
        return run_one_cell(selection, self.ctx, self)


def run_experiment(task_root: Path, spec: RunSpec, output_root: Path) -> RunSummary:
    ctx = _RunContext(spec=spec, output_root=output_root, model_digest=_resolve_run_digest(spec))
    return execute_run(task_root, ctx, _DefaultRunOperations(ctx))

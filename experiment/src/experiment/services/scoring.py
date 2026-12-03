"""Score experiment trials, rescore runs/archives, run determinism gate, and load summaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from experiment import oracle
from experiment.adapters.runtime.harness_io import TASK_ROOT
from experiment.adapters.storage import run_store
from experiment.adapters.storage.run_archive import RunArchive
from experiment.adapters.tasks.task_repository import discover_task_files, load_task
from experiment.domain.run import ExperimentRun
from experiment.oracle._base import DeterminismReport
from experiment.services.reports import RunSummary
from experiment.services.scoring_workflow import SummaryNotFoundError as SummaryNotFoundError
from experiment.services.scoring_workflow import TrialLocation
from experiment.services.scoring_workflow import load_summary as load_summary_workflow
from experiment.services.scoring_workflow import rescore_run as rescore_workflow


def score_cell(task_path: Path, cell: Path) -> dict[str, Any]:
    return oracle.evaluate_task(task_path, cell).to_dict()


def run_determinism_gate(task_path: Path, artifacts_dir: Path) -> DeterminismReport:
    """Run the task oracle three times against fixed artifacts."""
    return oracle.run_determinism_gate(task_path, artifacts_dir)


class _DefaultRescoreOperations:
    def is_archive(self, path: Path) -> bool:
        return run_store.is_file(path) and path.suffix == ".zip"

    def archive_run(self, path: Path) -> ExperimentRun:
        with RunArchive.open(path) as archive:
            return archive.run

    def read_summary(self, path: Path) -> dict[str, object] | None:
        if not run_store.is_file(path):
            return None
        return run_store.read_json_mapping(path)

    def task_paths(self, root: Path) -> dict[str, Path]:
        return {load_task(path).id: path for path in discover_task_files(root)}

    def discover_trials(self, root: Path) -> list[TrialLocation]:
        return list(run_store.discover_cells(root))

    def score_trial(self, task_path: Path, trial: TrialLocation) -> dict[str, Any]:
        return score_cell(task_path, trial.path)


def rescore_run(run_dir: Path, task_root: Path | None = None) -> RunSummary | None:
    """Build a display summary from a run directory or zip archive, or return None."""
    root = task_root if task_root is not None else TASK_ROOT
    return rescore_workflow(run_dir, root, _DefaultRescoreOperations())


def load_summary(run_dir: Path) -> RunSummary:
    """Read an existing summary from a directory or ``RunArchive`` zip."""
    return load_summary_workflow(run_dir, _DefaultRescoreOperations())

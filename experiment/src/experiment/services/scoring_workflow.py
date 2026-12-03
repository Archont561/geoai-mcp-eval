"""Rescore a run through injected task, artifact and oracle operations."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from experiment.domain.run import ExperimentRun, TrialMeasurement
from experiment.services.reports import CheckView, RunSummary, TrialSummary


class TrialLocation(Protocol):
    """Identity and location of a trial in a run directory."""

    @property
    def task_id(self) -> str:
        """Provide this operation from the infrastructure boundary."""

    @property
    def arm(self) -> str:
        """Provide this operation from the infrastructure boundary."""

    @property
    def repetition(self) -> int:
        """Provide this operation from the infrastructure boundary."""

    @property
    def path(self) -> Path:
        """Provide this operation from the infrastructure boundary."""


def _rescore_cell(report: dict[str, Any], cell: TrialLocation) -> TrialSummary:
    checks = tuple(CheckView.from_mapping(c) for c in report.get("checks", ()))
    return TrialSummary(
        task=cell.task_id,
        arm=cell.arm,
        repetition=cell.repetition,
        status="rescored",
        oracle_passed=bool(report["passed"]),
        checks=checks,
        wall_s="—",
        raw={
            **report,
            "task": cell.task_id,
            "arm": cell.arm,
            "repetition": cell.repetition,
            "status": "rescored",
            "wall_s": "—",
            "oracle_passed": report["passed"],
        },
    )


def _archive_cell_row(measurement: TrialMeasurement) -> TrialSummary:
    arm = "A" if measurement.key.paradigm == "typed_mcp" else "B"
    checks = tuple(
        CheckView(assertion_id=a.assertion_id, passed=a.passed, detail=a.detail)
        for a in measurement.assertions
    )
    passed = bool(measurement.outcomes.task_success)
    wall = round(measurement.economics.wall_seconds or 0.0, 2)
    return TrialSummary(
        task=measurement.key.task_id,
        arm=arm,
        paradigm=measurement.key.paradigm,
        status="ok" if passed else "error",
        wall_s=wall,
        oracle_passed=passed,
        checks=checks,
    )


def _summary_from_archive(run: ExperimentRun) -> RunSummary:
    cells = tuple(_archive_cell_row(m) for m in run.measurements.values())
    model_pin = run.provenance.model
    driver = (model_pin.backend_id if model_pin else None) or "archive"
    model = (model_pin.tag if model_pin else None) or "—"
    passed = sum(1 for cell in cells if cell.oracle_passed)
    return RunSummary(
        run_id=run.run_id,
        prototype=run.stage != "study",
        driver=driver,
        model=model,
        generated_at=run.created_at.isoformat(),
        cells=cells,
        passed=passed,
        total=len(cells),
    )


class RescoreOperations(Protocol):
    """Storage and evaluation operations supplied to the scoring workflow."""

    def is_archive(self, path: Path) -> bool:
        """Provide this operation from the infrastructure boundary."""

    def archive_run(self, path: Path) -> ExperimentRun:
        """Provide this operation from the infrastructure boundary."""

    def task_paths(self, root: Path) -> dict[str, Path]:
        """Provide this operation from the infrastructure boundary."""

    def discover_trials(self, root: Path) -> list[TrialLocation]:
        """Provide this operation from the infrastructure boundary."""

    def score_trial(self, task_path: Path, trial: TrialLocation) -> dict[str, Any]:
        """Provide this operation from the infrastructure boundary."""


def rescore_run(run_dir: Path, task_root: Path, operations: RescoreOperations) -> RunSummary | None:
    """Return an archive summary or evaluate known trials from a directory."""
    if operations.is_archive(run_dir):
        return _summary_from_archive(operations.archive_run(run_dir))
    tasks = operations.task_paths(task_root)
    rows: list[TrialSummary] = []
    for trial in operations.discover_trials(run_dir):
        if trial.task_id in tasks:
            report = operations.score_trial(tasks[trial.task_id], trial)
            rows.append(_rescore_cell(report, trial))
    cells = tuple(rows)
    if not cells:
        return None
    return RunSummary(
        run_id=run_dir.name,
        prototype=True,
        driver="rescore",
        model="—",
        generated_at="",
        cells=cells,
        passed=sum(1 for cell in cells if cell.oracle_passed),
        total=len(cells),
    )


class SummaryNotFoundError(Exception):
    """A run has no readable stored summary at the requested path."""


class SummaryReader(Protocol):
    """Operations needed to load stored directory or archive summaries."""

    def is_archive(self, path: Path) -> bool:
        """Identify a ZIP archive."""

    def archive_run(self, path: Path) -> ExperimentRun:
        """Read a validated archive summary."""

    def read_summary(self, path: Path) -> dict[str, object] | None:
        """Read a stored summary mapping, or None if it is unavailable."""


def load_summary(run_dir: Path, reader: SummaryReader) -> RunSummary:
    """Load an archive or directory summary, preserving missing-summary semantics."""
    if reader.is_archive(run_dir):
        return _summary_from_archive(reader.archive_run(run_dir))
    path = run_dir / "summary.json"
    raw = reader.read_summary(path)
    if raw is None:
        raise SummaryNotFoundError(path)
    return RunSummary.from_mapping(raw)

"""Archive packing orchestration over externally supplied operations."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from experiment.domain.run import (
    ArtifactRef,
    CostAndProcessMetrics,
    EnforcementLevel,
    ExperimentRun,
    MeasurementContext,
    RunProvenance,
    RunStage,
    Treatment,
    TrialKey,
    TrialMeasurement,
    TrialRecord,
    arm_to_paradigm,
    parse_enforcement_level,
    parse_execution_status,
)
from experiment.services.reports import ArchiveOverview, TrialOverview
from experiment.services.scoring_workflow import TrialLocation


class PackOptions(BaseModel):
    """Options for packing a run or harvest directory into one archive."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_dir: Path
    output_zip: Path | None = None
    run_id: str = ""
    stage: RunStage = RunStage.PILOT
    arms: tuple[str, ...] = ("A", "B")
    repetitions: int = Field(default=2, ge=1)
    fail_on_missing: bool = False
    skip_oracle: bool = False
    run_harvest: bool = False


TrialPayloads = dict[str, dict[str, bytes]]


class PackOperations(Protocol):
    """External operations required by the archive packing workflow."""

    def prepare_source(self, path: Path) -> Path:
        """Resolve the source directory."""

    def run_id(self, opts: PackOptions, source: Path) -> str:
        """Choose the run identifier."""

    def harvest(self, source: Path, run_id: str, opts: PackOptions) -> RuntimeError | None:
        """Optionally harvest, returning a deferred harvest error."""

    def collect(
        self, source: Path
    ) -> tuple[dict[str, TrialRecord], dict[str, TrialMeasurement], TrialPayloads]:
        """Read trial records, measurements and payloads."""

    def provenance(self, source: Path) -> RunProvenance:
        """Read provenance for this run."""

    def now(self) -> datetime:
        """Return the archive creation time."""

    def summary(self, source: Path, run_id: str) -> str:
        """Render the source summary."""

    def output_path(self, source: Path, run_id: str) -> Path:
        """Compute the default output path."""

    def write(self, path: Path, run: ExperimentRun, payloads: TrialPayloads, summary: str) -> None:
        """Write the archive."""

    def notices(self, run: ExperimentRun, payloads: TrialPayloads) -> None:
        """Emit notices after the archive is written."""


def pack_archive(opts: PackOptions, operations: PackOperations) -> tuple[ExperimentRun, Path]:
    """Pack a run, preserving the deferred-harvest-error behavior."""
    source = operations.prepare_source(opts.source_dir)
    run_id = operations.run_id(opts, source)
    harvest_error = operations.harvest(source, run_id, opts)
    trials, measurements, payloads = operations.collect(source)
    provenance = operations.provenance(source)
    run = ExperimentRun(
        run_id=run_id,
        stage=opts.stage,
        created_at=operations.now(),
        provenance=provenance,
        trials=trials,
        measurements=measurements,
    )
    summary = operations.summary(source, run_id)
    output = opts.output_zip or operations.output_path(source, run_id)
    operations.write(output, run, payloads, summary)
    operations.notices(run, payloads)
    if harvest_error is not None:
        raise harvest_error
    return run, output


class ArchiveReader(Protocol):
    """Read validated archives and directory summaries without exposing storage."""

    def read(self, path: Path) -> tuple[ExperimentRun, str | None]:
        """Return a validated run and its optional cached Markdown."""

    def is_archive(self, path: Path) -> bool:
        """Report whether a target is a ZIP archive."""

    def directory_summary(self, path: Path, run_id: str) -> str:
        """Render a directory summary."""


def _trial_row(m: TrialMeasurement) -> TrialOverview:
    return TrialOverview(
        trial_id=m.key.slug,
        task_id=m.key.task_id,
        paradigm=m.key.paradigm,
        enforcement_level=m.key.enforcement_level,
        repetition=m.key.repetition,
        task_success=m.outcomes.task_success,
        predicate_score=m.outcomes.predicate_score,
        silent_invalid=m.outcomes.silent_invalid,
    )


def _overview(run: ExperimentRun, cached: str | None) -> ArchiveOverview:
    items = list(run.measurements.values())
    n_trials = len(run.trials)
    n_passed = sum(1 for item in items if item.outcomes.task_success)
    scores = [item.outcomes.predicate_score for item in items]
    model = run.provenance.model
    success_rate = n_passed / n_trials if n_trials else 0.0
    mean_score = round(sum(scores) / len(scores) if scores else 0.0, 4)
    rows = tuple(_trial_row(item) for item in items)
    return ArchiveOverview(
        run_id=run.run_id,
        stage=run.stage,
        schema_version=run.schema_version,
        model=model.tag if model else None,
        model_digest=model.digest if model else None,
        trial_count=n_trials,
        task_success_count=n_passed,
        task_success_rate=success_rate,
        mean_predicate_score=mean_score,
        has_summary=cached is not None,
        trials=rows,
    )


def inspect_archive(path: Path, reader: ArchiveReader) -> ArchiveOverview:
    """Validate and summarize an archive using a supplied reader."""
    run, cached = reader.read(path)
    return _overview(run, cached)


def render_summary(target: Path, run_id: str, reader: ArchiveReader) -> str:
    """Render a cached archive summary or synthesize one from its measurements."""
    if not reader.is_archive(target):
        return reader.directory_summary(target, run_id)
    run, cached = reader.read(target)
    if cached is not None:
        return cached
    return format_archive_summary(_overview(run, cached))


def format_archive_summary(overview: ArchiveOverview) -> str:
    """Format the fallback digest without reading or modifying archive data."""
    return (
        f"# Experiment run `{overview.run_id}`\n\n"
        f"- Stage: `{overview.stage}`\n"
        f"- Trials: {overview.trial_count}\n"
        f"- Task Success Rate (TSR): {overview.task_success_rate:.2%}\n"
        f"- Mean Predicate Score (MPS): {overview.mean_predicate_score:.4f}\n"
    )


class CollectionOperations(Protocol):
    """Artifact access and measurement required to collect archive trials."""

    def task_paths(self) -> dict[str, Path]:
        """List known task paths by id."""

    def discover_trials(self, root: Path) -> list[TrialLocation]:
        """Enumerate trial directories."""

    def read_mapping(self, path: Path) -> dict[str, Any] | None:
        """Read an optional JSON mapping."""

    def files(self, path: Path) -> dict[str, bytes]:
        """Read trial payloads by relative path."""

    def artifact_refs(self, payloads: dict[str, bytes]) -> tuple[ArtifactRef, ...]:
        """Build artifact references for trial payloads."""

    def measure(self, task: Path, cell: Path, key: TrialKey, wall_s: float) -> TrialMeasurement:
        """Measure a trial using the task oracle."""


def _trial_enforcement(arm: str, raw: object) -> EnforcementLevel:
    if arm != "A" or not isinstance(raw, str):
        return "none"
    try:
        return parse_enforcement_level(raw)
    except ValueError:
        return "none"


def _existing_measurement(cell_dir: Path, ops: CollectionOperations) -> TrialMeasurement | None:
    score_doc = ops.read_mapping(cell_dir / "score.json")
    if score_doc is None or not isinstance(score_doc.get("measurement"), dict):
        return None
    try:
        return TrialMeasurement.model_validate(score_doc["measurement"])
    except (ValidationError, ValueError, TypeError):
        return None


def _resolve_measurement(
    task_map: dict[str, Path],
    cell_dir: Path,
    record: TrialRecord,
    current: tuple[float, TrialMeasurement | None],
    ops: CollectionOperations,
) -> TrialMeasurement:
    wall_s, existing = current
    if existing is not None and existing.key == record.key:
        return existing
    task_path = task_map.get(record.key.task_id)
    if task_path is not None:
        return ops.measure(task_path, cell_dir, record.key, wall_s)
    return TrialMeasurement.build(
        key=record.key,
        assertions=(),
        context=MeasurementContext(economics=CostAndProcessMetrics(wall_seconds=wall_s)),
    )


def _opt_str(mapping: dict[str, Any], key: str) -> str | None:
    value = mapping.get(key)
    return str(value) if value else None


def _build_trial_record(
    key: TrialKey,
    manifest: dict[str, Any],
    payloads: dict[str, bytes],
    ops: CollectionOperations,
) -> TrialRecord:
    driver = str(manifest.get("driver") or manifest.get("stage") or "scripted")
    treatment = Treatment(paradigm=key.paradigm, enforcement_level=key.enforcement_level)
    return TrialRecord(
        key=key,
        treatment=treatment,
        driver=driver,
        model_tag=_opt_str(manifest, "model"),
        model_digest=_opt_str(manifest, "model_digest"),
        status=parse_execution_status(manifest.get("status")),
        error=_opt_str(manifest, "error"),
        abort_reason=_opt_str(manifest, "abort_reason"),
        artifacts=ops.artifact_refs(payloads),
    )


def _build_trial_key(
    cell: TrialLocation,
    manifest: dict[str, Any],
    existing: TrialMeasurement | None,
) -> TrialKey:
    enforce_raw = manifest.get("enforce") or (
        existing.key.enforcement_level if existing is not None else None
    )
    return TrialKey(
        task_id=cell.task_id,
        paradigm=arm_to_paradigm(cell.arm),
        enforcement_level=_trial_enforcement(cell.arm, enforce_raw),
        repetition=cell.repetition,
    )


def _build_trial_entry(
    task_map: dict[str, Path],
    cell: TrialLocation,
    ops: CollectionOperations,
) -> tuple[TrialRecord, TrialMeasurement, dict[str, bytes]]:
    manifest = ops.read_mapping(cell.path / "manifest.json") or {}
    existing = _existing_measurement(cell.path, ops)
    key = _build_trial_key(cell, manifest, existing)
    payloads = ops.files(cell.path)
    record = _build_trial_record(key, manifest, payloads, ops)
    measurement = _resolve_measurement(
        task_map, cell.path, record, (float(manifest.get("wall_s") or 0.0), existing), ops
    )
    return record, measurement, payloads


def collect_trials(
    source_dir: Path, ops: CollectionOperations
) -> tuple[dict[str, TrialRecord], dict[str, TrialMeasurement], dict[str, dict[str, bytes]]]:
    """Build trial records and measurements from supplied artifact operations."""
    task_map = ops.task_paths()
    trials: dict[str, TrialRecord] = {}
    measurements: dict[str, TrialMeasurement] = {}
    payloads_map: dict[str, dict[str, bytes]] = {}
    for cell in ops.discover_trials(source_dir):
        record, measurement, payloads = _build_trial_entry(task_map, cell, ops)
        tid = record.trial_id
        trials[tid] = record
        measurements[tid] = measurement
        payloads_map[tid] = payloads
    return trials, measurements, payloads_map

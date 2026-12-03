"""Service boundary for packing, inspecting, summarizing, and pruning RunArchives."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from experiment.adapters import paths
from experiment.adapters.github_workflow import GitHubWorkflowAdapter
from experiment.adapters.storage import run_store
from experiment.adapters.storage.run_archive import (
    RunArchive,
    build_artifact_refs,
    collect_dir_files,
)
from experiment.adapters.tasks.task_repository import discover_task_files, load_task
from experiment.domain.run import (
    ArtifactRef,
    EnvironmentPin,
    ExperimentRun,
    ModelPin,
    RunProvenance,
    TrialKey,
    TrialMeasurement,
    TrialRecord,
)
from experiment.services import workflow
from experiment.services.archive_support import archive_notices, archive_workflow
from experiment.services.archive_support.archive_workflow import PackOptions, TrialPayloads
from experiment.services.archive_support.archive_workflow import pack_archive as pack_workflow
from experiment.services.measurement import TrialMeasurementOptions, measure_trial
from experiment.services.reports import ArchiveOverview
from experiment.services.scoring_workflow import TrialLocation
from experiment.services.workflow_support import workflow_summary


def _default_zip_path(source_dir: Path, run_id: str) -> Path:
    return source_dir.parent / f"experiment-run-{run_id}.zip"


def _read_environment_pin(source_dir: Path) -> EnvironmentPin:
    pins = run_store.read_env_pins(source_dir)
    return EnvironmentPin(
        repo_sha=pins.get("repo_sha"),
        pixi_lock_sha256=pins.get("pixi_lock_sha256"),
        python=pins.get("python"),
        ollama=pins.get("ollama"),
        qgis=pins.get("qgis"),
    )


def _read_model_pin(source_dir: Path) -> ModelPin | None:
    pin_file = run_store.find_first(source_dir, "model-digest.txt")
    if pin_file is None:
        return None
    parts = run_store.read_text(pin_file).strip().split()
    if not parts:
        return None
    digest = parts[1] if len(parts) >= 2 else None
    return ModelPin(backend_id="local", tag=parts[0], digest=digest)


def _maybe_run_harvest(source_dir: Path, rid: str, opts: PackOptions) -> RuntimeError | None:
    if not opts.run_harvest:
        return None
    try:
        workflow.run_harvest(
            workflow.HarvestConfig(
                harvest_dir=source_dir,
                arms=opts.arms,
                repetitions=opts.repetitions,
                fail_on_missing=opts.fail_on_missing,
                skip_oracle=opts.skip_oracle,
                run_id=rid,
            )
        )
    except RuntimeError as exc:
        return exc
    return None


class _CollectionAdapter:
    def task_paths(self) -> dict[str, Path]:
        return {load_task(p).id: p for p in discover_task_files(paths.tasks_root())}

    def discover_trials(self, root: Path) -> list[TrialLocation]:
        return list(run_store.discover_cells(root))

    def read_mapping(self, path: Path) -> dict[str, Any] | None:
        return run_store.read_json_mapping(path)

    def files(self, path: Path) -> dict[str, bytes]:
        return collect_dir_files(path)

    def artifact_refs(self, payloads: dict[str, bytes]) -> tuple[ArtifactRef, ...]:
        return tuple(build_artifact_refs(payloads))

    def measure(self, task: Path, cell: Path, key: TrialKey, wall_s: float) -> TrialMeasurement:
        return measure_trial(
            task, cell, key=key, options=TrialMeasurementOptions(wall_seconds=wall_s)
        )


class _DefaultPackOperations:
    def prepare_source(self, path: Path) -> Path:
        return path.resolve()

    def run_id(self, opts: PackOptions, source: Path) -> str:
        return workflow.resolve_run_id(opts.run_id) if opts.run_id else source.name

    def harvest(self, source: Path, run_id: str, opts: PackOptions) -> RuntimeError | None:
        return _maybe_run_harvest(source, run_id, opts)

    def collect(
        self, source: Path
    ) -> tuple[dict[str, TrialRecord], dict[str, TrialMeasurement], TrialPayloads]:
        return archive_workflow.collect_trials(source, _CollectionAdapter())

    def provenance(self, source: Path) -> RunProvenance:
        return RunProvenance(
            environment=_read_environment_pin(source), model=_read_model_pin(source)
        )

    def now(self) -> datetime:
        return datetime.now(UTC)

    def summary(self, source: Path, run_id: str) -> str:
        return workflow_summary.render_summary(harvest_dir=source, run_id=run_id)

    def output_path(self, source: Path, run_id: str) -> Path:
        return _default_zip_path(source, run_id)

    def write(self, path: Path, run: ExperimentRun, payloads: TrialPayloads, summary: str) -> None:
        RunArchive.write(path, run, trial_files=payloads, summary_markdown=summary)

    def notices(self, run: ExperimentRun, payloads: TrialPayloads) -> None:
        archive_notices.emit_ci_notices(run, payloads)


def pack_archive(opts: PackOptions) -> tuple[ExperimentRun, Path]:
    """Pack a harvest or local run directory into a single ``RunArchive`` zip."""
    return pack_workflow(opts, _DefaultPackOperations())


class _DefaultArchiveReader:
    def read(self, path: Path) -> tuple[ExperimentRun, str | None]:
        with RunArchive.open(path) as archive:
            return archive.run, archive.summary_markdown()

    def is_archive(self, path: Path) -> bool:
        return run_store.is_file(path) and path.suffix == ".zip"

    def directory_summary(self, path: Path, run_id: str) -> str:
        return workflow_summary.render_summary(harvest_dir=path, run_id=run_id)


def inspect_archive(archive_path: Path) -> ArchiveOverview:
    """Validate and return a structured overview of a ``RunArchive`` zip."""
    return archive_workflow.inspect_archive(archive_path, _DefaultArchiveReader())


def render_summary(target: Path, run_id: str = "") -> str:
    """Render Markdown summary from a ``RunArchive`` zip or a harvest directory."""
    return archive_workflow.render_summary(target, run_id, _DefaultArchiveReader())


def prune_ci_artifacts(keep_name: str, run_id: str = "") -> list[str]:
    """Delete intermediate GitHub Actions artifacts for the run, keeping ``keep_name``."""
    return GitHubWorkflowAdapter().prune_run_artifacts(keep_name, run_id=run_id)

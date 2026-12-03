"""Archive workflow behavior through fake ports."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from experiment.domain.run import ExperimentRun, RunProvenance
from experiment.services.archive_support.archive_workflow import (
    PackOptions,
    TrialPayloads,
    pack_archive,
)


class FakePack:
    def __init__(self, failure: bool) -> None:
        self.failure = failure
        self.events: list[str] = []

    def prepare_source(self, path: Path) -> Path:
        return path

    def run_id(self, opts: PackOptions, source: Path) -> str:
        return source.name

    def harvest(self, source: Path, run_id: str, opts: PackOptions) -> RuntimeError | None:
        return RuntimeError("harvest failed") if self.failure else None

    def collect(self, source: Path) -> tuple[dict, dict, TrialPayloads]:
        return {}, {}, {}

    def provenance(self, source: Path) -> RunProvenance:
        return RunProvenance()

    def now(self) -> datetime:
        return datetime(2025, 1, 1, tzinfo=UTC)

    def summary(self, source: Path, run_id: str) -> str:
        return "summary"

    def output_path(self, source: Path, run_id: str) -> Path:
        return Path(f"{run_id}.zip")

    def write(self, path: Path, run: ExperimentRun, payloads: TrialPayloads, summary: str) -> None:
        assert (path, run.run_id, summary) == (Path("run.zip"), "run", "summary")
        self.events.append("write")

    def notices(self, run: ExperimentRun, payloads: TrialPayloads) -> None:
        self.events.append("notice")


@given(failed=st.booleans())
def test_archive_written_before_harvest_error_is_reported(failed: bool) -> None:
    operations = FakePack(failed)
    if failed:
        with pytest.raises(RuntimeError, match="harvest failed"):
            pack_archive(PackOptions(source_dir=Path("run")), operations)
    else:
        run, path = pack_archive(PackOptions(source_dir=Path("run")), operations)
        assert (run.run_id, path) == ("run", Path("run.zip"))
    assert operations.events == ["write", "notice"]


@given(cached=st.one_of(st.none(), st.text()))
def test_archive_reader_uses_cached_summary_or_overview(cached: str | None) -> None:
    from experiment.services.archive_support.archive_workflow import inspect_archive, render_summary

    class Reader:
        def read(self, path: Path) -> tuple[ExperimentRun, str | None]:
            run = ExperimentRun(
                run_id="example",
                stage="pilot",
                created_at=datetime(2025, 1, 1, tzinfo=UTC),
                provenance=RunProvenance(),
                trials={},
                measurements={},
            )
            return run, cached

        def is_archive(self, path: Path) -> bool:
            return True

        def directory_summary(self, path: Path, run_id: str) -> str:
            raise AssertionError("unexpected directory")

    reader = Reader()
    assert inspect_archive(Path("example.zip"), reader).has_summary == (cached is not None)
    summary = render_summary(Path("example.zip"), "", reader)
    assert summary == cached if cached is not None else "example" in summary


@given(failed_harvest=st.booleans())
def test_archive_write_failure_propagates_without_notices(failed_harvest: bool) -> None:
    class FailedWrite(FakePack):
        def write(
            self, path: Path, run: ExperimentRun, payloads: TrialPayloads, summary: str
        ) -> None:
            raise OSError("archive write failed")

    operations = FailedWrite(failed_harvest)
    with pytest.raises(OSError, match="archive write failed"):
        pack_archive(PackOptions(source_dir=Path("run")), operations)
    assert operations.events == []


@given(known_task=st.booleans())
def test_collection_uses_artifact_and_measurement_ports(known_task: bool) -> None:
    from dataclasses import dataclass

    from experiment.domain.run import TrialMeasurement
    from experiment.services.archive_support.archive_workflow import collect_trials

    @dataclass(frozen=True)
    class Trial:
        task_id: str = "task"
        arm: str = "B"
        repetition: int = 1
        path: Path = Path("run/cell")

    class Reader:
        measured = False

        def task_paths(self) -> dict:
            return {"task": Path("task.yaml")} if known_task else {}

        def discover_trials(self, root: Path) -> list:
            return [Trial()]

        def read_mapping(self, path: Path) -> dict | None:
            return {"wall_s": 2.0} if path.name == "manifest.json" else None

        def files(self, path: Path) -> dict:
            return {"output.txt": b"result"}

        def artifact_refs(self, payloads: dict) -> tuple:
            assert payloads == {"output.txt": b"result"}
            return ()

        def measure(self, task: Path, cell: Path, key: object, wall_s: float) -> TrialMeasurement:
            self.measured = True
            assert task == Path("task.yaml") and wall_s == 2.0
            return TrialMeasurement.build(key=key, assertions=())

    reader = Reader()
    records, measurements, payloads = collect_trials(Path("run"), reader)
    assert len(records) == len(measurements) == len(payloads) == 1
    assert reader.measured is known_task

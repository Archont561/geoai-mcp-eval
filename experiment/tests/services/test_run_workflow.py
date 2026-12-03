"""Properties of run orchestration with injected task and trial operations."""

from pathlib import Path
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from experiment.domain.task import Task
from experiment.services.run_workflow import execute_trials
from experiment.services.runners.ports import RunSpec


@pytest.fixture
def run_spec_factory():
    """Build an independent run specification for each generated example."""

    def make(**overrides: Any) -> RunSpec:
        values: dict[str, Any] = {
            "arms": ("A",),
            "task_ids": None,
            "driver": "scripted",
            "model": "m",
            "host": "",
        }
        return RunSpec(**(values | overrides))

    return make


class FakeOperations:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, int]] = []

    def discover_tasks(self, root: Path) -> list[Path]:
        return [root / "first.yaml", root / "second.yaml"]

    def load_task(self, path: Path) -> Task:
        return Task.model_construct(id=path.stem)

    def run_trial(self, path: Path, task: Task, arm: str, repetition: int) -> dict[str, Any]:
        self.calls.append((task.id, arm, repetition))
        return {"task": task.id, "arm": arm, "repetition": repetition}


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(repetitions=st.integers(min_value=1, max_value=5))
def test_trials_follow_selected_task_arm_repetition_order(
    run_spec_factory, repetitions: int
) -> None:
    operations = FakeOperations()
    spec = run_spec_factory(arms=("A", "B"), task_ids=("second",), repetitions=repetitions)
    results = execute_trials(Path("suite"), spec, operations)
    assert operations.calls == [
        ("second", arm, repetition)
        for arm in ("A", "B")
        for repetition in range(1, repetitions + 1)
    ]
    assert len(results) == 2 * repetitions


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(failure=st.text(alphabet="abcdef", min_size=1, max_size=12))
def test_task_loading_errors_stop_the_run(run_spec_factory, failure: str) -> None:
    class FailingOperations(FakeOperations):
        def load_task(self, path: Path) -> Task:
            raise RuntimeError(failure)

    operations = FailingOperations()
    spec = run_spec_factory()
    try:
        execute_trials(Path("suite"), spec, operations)
    except RuntimeError as exc:
        assert str(exc) == failure
    else:
        raise AssertionError("Task-loading failure must propagate")
    assert operations.calls == []


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(repetitions=st.integers(min_value=1, max_value=5))
def test_empty_run_writes_summary_and_manifest_through_ports(
    run_spec_factory, repetitions: int
) -> None:
    from datetime import UTC, datetime

    from experiment.services.run_workflow import RunContext, execute_run

    class EmptyRun(FakeOperations):
        def __init__(self) -> None:
            super().__init__()
            self.files: dict[str, dict[str, Any]] = {}

        def now(self) -> datetime:
            return datetime(2025, 1, 1, tzinfo=UTC)

        def model_label(self, driver: str, model: str) -> str:
            return model

        def write(self, path: Path, document: dict[str, Any]) -> None:
            self.files[path.name] = document

    operations = EmptyRun()
    spec = run_spec_factory(task_ids=("missing",), repetitions=repetitions)
    ctx = RunContext(spec=spec, output_root=Path("run"), model_digest=None)
    summary = execute_run(Path("suite"), ctx, operations)
    assert summary.total == 0
    assert set(operations.files) == {"summary.json", "manifest.json"}
    assert operations.files["manifest.json"]["totals"]["cells"] == 0


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(rep=st.integers(min_value=1, max_value=5))
def test_cell_setup_injects_transcript_and_execution(run_spec_factory, rep: int) -> None:
    from experiment.services.run_workflow import CellSelection, RunContext, run_one_cell

    class CellPorts:
        def __init__(self) -> None:
            self.events: list[dict[str, Any]] = []

        def cell_dir(self, root: Path, task_id: str, arm: str, repetition: int) -> Path:
            return root / f"{task_id}-{arm}-{repetition}"

        def append_transcript(self, cell: Path, record: dict[str, Any]) -> None:
            self.events.append(record)

        def execute_cell(self, request: Any) -> dict[str, Any]:
            assert self.events[0]["repetition"] == request.repetition
            return {"cell": request.cell, "task": request.task.id}

        def model_label(self, driver: str, model: str) -> str:
            return model

    ports = CellPorts()
    spec = run_spec_factory()
    ctx = RunContext(spec=spec, output_root=Path("run"), model_digest=None)
    task = Task.model_construct(id="task", required_traps=())
    selected = CellSelection(task_path=Path("task.yaml"), task=task, arm="A", repetition=rep)
    result = run_one_cell(selected, ctx, ports)
    assert result == {"cell": Path(f"run/task-A-{rep}"), "task": "task"}

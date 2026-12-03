"""Trial execution semantics through fake ports."""

from pathlib import Path
from typing import Any

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from experiment.services.run_support.trial_workflow import run_trial


class Measurement:
    def model_dump(self, *, mode: str) -> dict[str, Any]:
        return {"measured": True}


class FakeTrial:
    def __init__(self, failed: bool) -> None:
        self.failed = failed
        self.events: list[dict[str, Any]] = []
        self.document: dict[str, Any] = {}

    def time(self) -> float:
        return 10.0

    def driver(self, request: Any):
        def execute(req: Any) -> None:
            if self.failed:
                raise RuntimeError("driver failure")

        return execute

    def append_transcript(self, cell: Path, record: dict[str, Any]) -> None:
        self.events.append(record)

    def score(self, task_path: Path, cell: Path) -> dict[str, Any]:
        return {"passed": True, "checks": []}

    def measure(self, task_path: Path, cell: Path, key: Any, economics: Any) -> Measurement:
        return Measurement()

    def enforcement(self, value: str) -> str:
        return value

    def write(self, path: Path, document: dict[str, Any]) -> None:
        self.document = document

    def model_label(self, driver: str, model: str) -> str:
        return model


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(failed=st.booleans())
def test_trial_driver_failures_are_recorded_and_scores_are_written(
    sample_cell_request: Any, failed: bool
) -> None:
    ops = FakeTrial(failed)
    result = run_trial(sample_cell_request, ops)
    assert result["status"] == ("error" if failed else "ok")
    assert result["error"] == ("driver failure" if failed else None)
    assert ops.document["meta"]["status"] == result["status"]
    assert ops.events[-1]["event"] == "usage_summary"


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(tokens=st.integers(min_value=2, max_value=1000))
def test_token_cap_is_aborted_but_scoring_still_runs(sample_cell_request: Any, tokens: int) -> None:
    from experiment.domain.usage import TokenCapExceededError

    class Limited(FakeTrial):
        def driver(self, request: Any):
            def execute(req: Any) -> None:
                raise TokenCapExceededError(tokens, 1)

            return execute

    ops = Limited(False)
    result = run_trial(sample_cell_request, ops)
    assert result["status"] == "aborted"
    assert result["abort_reason"] == "token_cap_exceeded"
    assert ops.document["passed"] is True


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(interrupted=st.booleans())
def test_unexpected_scoring_failures_and_interruptions_propagate(
    sample_cell_request: Any, interrupted: bool
) -> None:
    import pytest

    class BrokenScore(FakeTrial):
        def score(self, task_path: Path, cell: Path) -> dict[str, Any]:
            error = KeyboardInterrupt if interrupted else RuntimeError
            raise error("scoring failed")

    ops = BrokenScore(False)
    error = KeyboardInterrupt if interrupted else RuntimeError
    with pytest.raises(error, match="scoring failed"):
        run_trial(sample_cell_request, ops)
    assert not ops.document

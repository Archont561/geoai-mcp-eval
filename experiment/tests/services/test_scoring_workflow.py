"""Properties of rescoring through injected operations."""

from dataclasses import dataclass
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from experiment.domain.run import ExperimentRun
from experiment.services.scoring_workflow import rescore_run


@dataclass(frozen=True)
class Trial:
    task_id: str
    arm: str = "A"
    repetition: int = 1
    path: Path = Path("trial")


class FakeScoring:
    def __init__(self, known: bool) -> None:
        self.known = known
        self.scored: list[str] = []

    def is_archive(self, path: Path) -> bool:
        return False

    def archive_run(self, path: Path) -> ExperimentRun:
        raise AssertionError("A directory must not be opened as an archive")

    def task_paths(self, root: Path) -> dict[str, Path]:
        return {"known": root / "known.yaml"} if self.known else {}

    def discover_trials(self, root: Path) -> list[Trial]:
        return [Trial("known"), Trial("unknown")]

    def score_trial(self, task_path: Path, trial: Trial) -> dict:
        self.scored.append(trial.task_id)
        return {"passed": True, "checks": []}


@given(known=st.booleans())
def test_rescoring_only_evaluates_trials_with_known_tasks(known: bool) -> None:
    operations = FakeScoring(known)
    summary = rescore_run(Path("run"), Path("suite"), operations)
    assert operations.scored == (["known"] if known else [])
    if known:
        assert summary is not None
        assert (summary.run_id, summary.total, summary.passed) == ("run", 1, 1)
    else:
        assert summary is None


@given(archive=st.booleans())
def test_missing_directory_summary_is_explicit(archive: bool) -> None:
    from experiment.services.scoring_workflow import SummaryNotFoundError, load_summary

    class Reader:
        def is_archive(self, path: Path) -> bool:
            return archive

        def archive_run(self, path: Path) -> ExperimentRun:
            raise RuntimeError("invalid archive")

        def read_summary(self, path: Path) -> dict[str, object] | None:
            return None

    error = RuntimeError if archive else SummaryNotFoundError
    with pytest.raises(error):
        load_summary(Path("run"), Reader())

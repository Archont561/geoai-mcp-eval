"""Unit tests for ``experiment_plugin._io``."""

from __future__ import annotations

from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from experiment_plugin import _io


@given(
    payload=st.text(
        alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\r"),
        max_size=200,
    )
)
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_write_atomic_text_roundtrips_arbitrary_utf8(tmp_path: Path, payload: str) -> None:
    target = tmp_path / "prop.txt"
    _io.write_atomic_text(target, payload, prefix=".prop-")
    assert target.read_text(encoding="utf-8") == payload
    assert not list(tmp_path.glob(".prop-*.tmp"))


@given(numbers=st.lists(st.integers(), max_size=12))
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_json_log_preserves_entries_in_order(tmp_path: Path, numbers: list[int]) -> None:
    import json

    log = tmp_path / "events.jsonl"
    log.unlink(missing_ok=True)
    for number in numbers:
        _io.append_jsonl(log, {"seq": number})
    if numbers:
        entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        assert entries == [{"seq": number} for number in numbers]
    else:
        assert not log.exists()


@given(payload=st.dictionaries(st.text(min_size=1), st.integers(), max_size=10))
def test_formatted_json_roundtrips_with_sorted_keys(payload: dict[str, int]) -> None:
    import json

    text = _io.format_json(payload)
    assert json.loads(text) == payload
    assert list(json.loads(text)) == sorted(payload)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(content=st.text(alphabet="abcdef", max_size=30))
def test_atomic_write_failure_preserves_target_and_removes_staging(
    tmp_path: Path, content: str
) -> None:
    import pytest

    target = tmp_path / "record.json"
    target.write_text(content, encoding="utf-8")

    def fail() -> None:
        raise RuntimeError("hook failed")

    with pytest.raises(RuntimeError, match="hook failed"):
        _io.write_atomic_text(target, "replacement", prefix=".record-", before_replace=fail)
    assert target.read_text(encoding="utf-8") == content
    assert not list(tmp_path.glob(".record-*.tmp"))


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cancelled=st.booleans())
def test_atomic_context_cleans_up_when_caller_fails(tmp_path: Path, cancelled: bool) -> None:
    import pytest

    target = tmp_path / "record.json"
    error = KeyboardInterrupt if cancelled else RuntimeError
    with (
        pytest.raises(error),
        _io.atomic_text_file(target, prefix=".record-") as handle,
    ):
        handle.write("partial")
        raise error
    assert not target.exists()
    assert not list(tmp_path.glob(".record-*.tmp"))


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cancelled=st.booleans())
def test_atomic_fdopen_failure_closes_descriptor(
    tmp_path: Path, monkeypatch, cancelled: bool
) -> None:
    import os

    import pytest

    real_close = os.close
    closed = []

    def close(fd: int) -> None:
        closed.append(fd)
        real_close(fd)

    def fail(*args, **kwargs):
        raise (KeyboardInterrupt if cancelled else OSError)("fdopen failed")

    with monkeypatch.context() as patch:
        patch.setattr(_io.os, "close", close)
        patch.setattr(_io.os, "fdopen", fail)
        with pytest.raises(KeyboardInterrupt if cancelled else OSError, match="fdopen failed"):
            _io.write_atomic_text(tmp_path / "record", "x", prefix=".record-")
    assert len(closed) == 1
    assert not list(tmp_path.glob(".record-*.tmp"))


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(cancelled=st.booleans())
def test_atomic_cleanup_failure_keeps_both_errors(
    tmp_path: Path, monkeypatch, cancelled: bool
) -> None:
    import pytest

    def fail_unlink(self, *args, **kwargs):
        raise OSError("unlink failed")

    error = KeyboardInterrupt if cancelled else RuntimeError
    with (
        monkeypatch.context() as patch,
        pytest.raises(BaseExceptionGroup) as caught,
    ):
        patch.setattr(Path, "unlink", fail_unlink)
        with _io.atomic_text_file(tmp_path / "record", prefix=".record-"):
            raise error("write failed")
    assert [str(e) for e in caught.value.exceptions] == ["write failed", "unlink failed"]

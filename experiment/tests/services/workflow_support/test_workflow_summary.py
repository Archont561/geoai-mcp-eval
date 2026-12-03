"""Unit tests for ``experiment.services.workflow_support.workflow_summary``."""

from __future__ import annotations

import json
from pathlib import Path

from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from experiment.services.workflow_support import workflow_summary


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@example(run_id="rid-sum", sha="deadbeef")
@given(
    run_id=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-", min_size=1, max_size=20),
    sha=st.text(alphabet="0123456789abcdef", min_size=8, max_size=40),
)
def test_render_summary_markdown_from_harvest_dir(tmp_path: Path, run_id: str, sha: str) -> None:
    harvest = tmp_path / "harvest"
    harvest.mkdir(exist_ok=True)
    (harvest / "env-pins.txt").write_text(f"repo_sha={sha}\npython=3.13\n", encoding="utf-8")
    (harvest / "summary.json").write_text(
        json.dumps(
            {
                "complete": True,
                "expected_cells": ["analysis-de9im-001/A/rep-1"],
                "logged_cells": ["analysis-de9im-001/A/rep-1"],
                "missing": [],
                "oracle": {"analysis-de9im-001/A/rep-1": "pass"},
            }
        ),
        encoding="utf-8",
    )
    md = workflow_summary.render_summary(harvest, run_id)
    assert run_id in md
    assert sha in md
    assert "COMPLETE" in md


@given(digest=st.text(alphabet="abcdef0123", max_size=10), response=st.text(max_size=30))
def test_format_summary_is_deterministic_and_preserves_model_data(
    digest: str, response: str
) -> None:
    from datetime import UTC, datetime

    data = workflow_summary.SummaryData(
        run_id="r1",
        pins={"repo_sha": "sha"},
        run_url="",
        report=None,
        digest=digest,
        smoke_present=True,
        smoke_response=response,
        generated_at=datetime(2025, 1, 1, tzinfo=UTC),
    )
    text = workflow_summary.format_summary(data)
    assert text == workflow_summary.format_summary(data)
    assert f"- Pin: `{digest}`" in text
    assert f"- Smoke completion: `{response}`" in text
    assert "_(generated 2025-01-01T00:00:00+00:00)_" in text

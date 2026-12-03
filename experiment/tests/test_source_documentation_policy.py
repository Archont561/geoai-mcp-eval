"""The repository layout gate keeps explanatory Markdown outside source trees."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from hypothesis import example, given, settings
from hypothesis import strategies as st

REPO_ROOT = Path(__file__).resolve().parents[2]
RULE = "forbid-markdown-in-source-trees"


def _check_policy(root: Path) -> subprocess.CompletedProcess[str]:
    shutil.copyfile(REPO_ROOT / ".alint.yml", root / ".alint.yml")
    return subprocess.run(
        ["alint", "check", "--only", RULE],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )


@settings(max_examples=15, deadline=None)
@example(root="experiment/src", nested="", suffix="md")
@example(root="experiment/src", nested="experiment/services/nested/", suffix="MD")
@example(root="experiment/tests", nested="nested/", suffix="md")
@example(root="experiment-qgis-plugin/experiment_plugin", nested="", suffix="md")
@example(root="experiment-qgis-plugin/tests", nested="nested/", suffix="md")
@example(root="tools", nested="nested/", suffix="md")
@given(
    root=st.sampled_from(
        [
            "experiment/src",
            "experiment/tests",
            "experiment-qgis-plugin/experiment_plugin",
            "experiment-qgis-plugin/tests",
            "tools",
        ]
    ),
    nested=st.sampled_from(["", "nested/", "nested/deeper/"]),
    suffix=st.sampled_from(["md", "MD", "Md", "mD"]),
)
def test_source_markdown_is_rejected(root: str, nested: str, suffix: str) -> None:
    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        relative = f"{root}/{nested}explanation.{suffix}"
        document = project / relative
        document.parent.mkdir(parents=True)
        document.write_text("Explanation\n", encoding="utf-8")
        result = _check_policy(project)
        assert result.returncode == 1, result.stdout + result.stderr
        assert RULE in result.stdout
        assert relative in result.stdout


@settings(max_examples=10, deadline=None)
@given(
    relative=st.sampled_from(
        [
            "docs/study/explanation.md",
            "backlog/docs/design.md",
            "README.md",
            "experiment-qgis-plugin/README.md",
            "experiment/features/README.md",
        ]
    )
)
def test_documentation_and_backlog_remain_allowed(relative: str) -> None:
    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        document = project / relative
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("Explanation\n", encoding="utf-8")
        result = _check_policy(project)
        assert result.returncode == 0, result.stdout + result.stderr

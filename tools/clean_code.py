"""Enforce rude Clean Code (CC, C901) rules strictly on production Python sources.

`rude check` treats Clean Code rules (`CC*`) as warnings and exits 0 even when
violations are found. This gate runs `rude check --format json` for `CC,C901`
against production sources and fails whenever any diagnostic is reported.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tasknest import tool

PRODUCTION_ROOTS = [
    "experiment/src",
    "experiment-qgis-plugin/experiment_plugin",
    "tools",
]

TEST_ROOTS = ["experiment/tests", "experiment-qgis-plugin/tests"]


def _parse_diagnostics(stdout: str) -> list[dict[str, object]]:
    diagnostics: list[dict[str, object]] = []
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        diagnostics.append(json.loads(line))
    return diagnostics


def _format_diagnostic(item: dict[str, object]) -> str:
    return (
        f"{item.get('file')}:{item.get('line')}:{item.get('column')}: "
        f"{item.get('code')} {item.get('message')}"
    )


def _rude_diagnostics(paths: list[str], selection: str) -> list[dict[str, object]]:
    cmd = [
        sys.executable,
        "-m",
        "rude",
        "check",
        *paths,
        "--config",
        "rude.toml",
        "--select",
        selection,
        "--format",
        "json",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.stderr:
        sys.stderr.write(result.stderr)
    diagnostics = _parse_diagnostics(result.stdout)
    if result.returncode != 0 and not diagnostics:
        raise SystemExit(result.returncode)
    return diagnostics


@tool(description="Fail on any rude Clean Code (CC, C901) violation in production Python code.")
def clean_code() -> None:
    """Enforce Clean Code rules and package facade rules, including test packages."""
    diagnostics = _rude_diagnostics(PRODUCTION_ROOTS, "CC,C901")
    initializers = [str(path) for root in TEST_ROOTS for path in Path(root).rglob("__init__.py")]
    if initializers:
        diagnostics.extend(_rude_diagnostics(initializers, "CC002,CC003,CC005"))
    if diagnostics:
        for item in diagnostics:
            print(_format_diagnostic(item), file=sys.stderr)
        print(
            f"\nClean Code check failed: {len(diagnostics)} violation(s) found.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    print("Clean Code check passed (0 CC/C901 violations).")

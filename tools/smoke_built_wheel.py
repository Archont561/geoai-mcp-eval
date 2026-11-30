"""Exercise the built wheel using the locked experiment runtime."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import zipfile

from tasknest import ToolContext, tool


@tool(description="Smoke-test the built wheel away from the source checkout.")
def smoke_built_wheel(ctx: ToolContext) -> None:
    """Import and run the artifact with dependencies from the default environment."""
    wheels = list((ctx.repo_root / "dist/release/python").glob("*.whl"))
    if len(wheels) != 1:
        raise ValueError("Expected exactly one built wheel")
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(wheels[0]) as archive:
            archive.extractall(tmp)
        env = dict(os.environ, PYTHONPATH=tmp, PYTHONNOUSERSITE="1")
        subprocess.run(
            [sys.executable, "-m", "experiment", "--help"],
            cwd=tmp,
            env=env,
            check=True,
        )

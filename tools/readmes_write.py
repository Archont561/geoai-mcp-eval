"""Regenerate the project README snapshots."""

from __future__ import annotations

import sys

from tasknest import ToolContext, tool


@tool(description="Regenerate the repository and QGIS plugin README snapshots.")
def readmes_write(ctx: ToolContext) -> None:
    """Write README snapshots from their maintained templates."""
    ctx.run([sys.executable, str(ctx.repo_root / "tools/_readmes.py"), "--write"])

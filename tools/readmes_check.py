"""Check the project README snapshots."""

from __future__ import annotations

import sys

from tasknest import ToolContext, tool


@tool(description="Check generated README snapshots match their templates.")
def readmes_check(ctx: ToolContext) -> None:
    """Fail if a generated README is missing or out of date."""
    ctx.run([sys.executable, str(ctx.repo_root / "tools/_readmes.py"), "--check"])

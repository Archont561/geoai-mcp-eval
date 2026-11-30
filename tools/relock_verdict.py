"""Exercise the relock workflow's queue and retry behavior with mocked GitHub calls."""

from __future__ import annotations

from tasknest import ToolContext, tool


@tool(description="Test relock verdict handling with a mocked GitHub Actions context.")
def relock_verdict(ctx: ToolContext) -> None:
    """Run the JavaScript harness used to verify the generated workflow override."""
    ctx.run(["node", "experiment/tests/relock_verdict_harness.js"])

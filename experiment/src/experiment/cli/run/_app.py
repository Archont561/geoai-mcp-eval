"""Explicit command registration."""

import typer

from experiment.cli._help import InvocationCommand
from experiment.cli._standalone import StandaloneGroup
from experiment.cli.run.all import run_all
from experiment.cli.run.codegen import run_codegen
from experiment.cli.run.mcp import run_mcp
from experiment.cli.run.smoke import run_smoke
from experiment.cli.run.trial import run_cell

app = typer.Typer(
    name="run",
    cls=StandaloneGroup,
    help="Execute experiment trials per paradigm or run a quick smoke probe.",
)
app.command("mcp", help="Run Arm A (typed MCP paradigm) trials.", cls=InvocationCommand)(run_mcp)
app.command("all", help="Run all agent paradigms (typed MCP + codegen).", cls=InvocationCommand)(
    run_all
)
app.command("codegen", cls=InvocationCommand)(run_codegen)
app.command("trial")(run_cell)
app.command("cell", hidden=True)(run_cell)
app.command("smoke")(run_smoke)

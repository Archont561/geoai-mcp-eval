"""Explicit command registration."""

import typer

from experiment.cli._help import InvocationCommand
from experiment.cli._standalone import StandaloneGroup
from experiment.cli.archive.inspect import inspect
from experiment.cli.archive.pack import pack
from experiment.cli.archive.prune_ci import prune_ci
from experiment.cli.archive.summary import summary

app = typer.Typer(
    name="archive",
    cls=StandaloneGroup,
    help="Pack, summarize, inspect, and prune RunArchive zip bundles.",
)
app.command("pack", cls=InvocationCommand)(pack)
app.command("summary")(summary)
app.command("inspect")(inspect)
app.command("prune-ci")(prune_ci)

"""Explicit command registration."""

import typer

from experiment.cli._standalone import StandaloneGroup
from experiment.cli.score.determinism import determinism
from experiment.cli.score.evaluate import evaluate
from experiment.cli.score.show import show

app = typer.Typer(
    name="score",
    cls=StandaloneGroup,
    help="Score runs against the oracle, verify determinism, and view results.",
)
app.command("rescore")(evaluate)
app.command("determinism")(determinism)
app.command("show")(show)

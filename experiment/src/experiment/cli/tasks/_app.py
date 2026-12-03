"""Explicit command registration."""

import typer

from experiment.cli._standalone import StandaloneGroup
from experiment.cli.tasks.list_tasks import list_tasks
from experiment.cli.tasks.show import show
from experiment.cli.tasks.validate import validate

app = typer.Typer(
    name="tasks",
    cls=StandaloneGroup,
    help="List, inspect, and validate benchmark tasks.",
)
app.command("ls")(list_tasks)
app.command("show")(show)
app.command("validate")(validate)

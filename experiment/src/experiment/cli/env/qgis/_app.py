"""Explicit command registration."""

import typer

from experiment.cli._standalone import StandaloneGroup
from experiment.cli.env.qgis.check import qgis_check
from experiment.cli.env.qgis.run import qgis_run

app = typer.Typer(
    name="qgis",
    cls=StandaloneGroup,
    help="PyQGIS sandbox: check availability, run scripts scrubbed.",
)
app.command("check")(qgis_check)
app.command("run")(qgis_run)

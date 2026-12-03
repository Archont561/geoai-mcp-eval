"""Explicit command registration."""

import typer

from experiment.cli._standalone import StandaloneGroup
from experiment.cli.env.backend_check import backend_check
from experiment.cli.env.mcp_ops import mcp_ops
from experiment.cli.env.mcp_selftest import mcp_selftest
from experiment.cli.env.model import model
from experiment.cli.env.preflight import preflight
from experiment.cli.env.qgis import app as _qgis_app
from experiment.cli.env.show_config import show_config

app = typer.Typer(
    name="env",
    cls=StandaloneGroup,
    help="Preflight checks, model pinning, MCP probes, and PyQGIS sandbox.",
)
app.add_typer(_qgis_app, name="qgis")
app.command("preflight")(preflight)
app.command("model")(model)
app.command("backend-check")(backend_check)
app.command("config")(show_config)
app.command("mcp-ops")(mcp_ops)
app.command("mcp-selftest")(mcp_selftest)

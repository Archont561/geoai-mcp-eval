"""Build a root Typer app by discovering sibling command modules.

A non-private module defining a module-level ``app`` is mounted as a command
group. Only the root owns invocation context initialization.
"""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

import typer

from experiment.cli._wiring import initialize_context


def create_app() -> typer.Typer:
    """Build a root CLI with its context initializer and discovered groups."""
    app = typer.Typer(
        help="Thesis experiment CLI: tasks, runs, scoring, archiving, and environments."
    )
    app.callback()(initialize_context)
    cli_dir = Path(__file__).resolve().parent
    for module_info in sorted(pkgutil.iter_modules([str(cli_dir)]), key=lambda info: info.name):
        if module_info.name.startswith("_"):
            continue
        module = importlib.import_module(f"experiment.cli.{module_info.name}")
        candidate = getattr(module, "app", None)
        if isinstance(candidate, typer.Typer):
            app.add_typer(candidate, name=module_info.name)
    return app

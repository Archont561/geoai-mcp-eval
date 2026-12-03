"""CLI factory and compatibility access to the composed root application."""

from __future__ import annotations

from typing import TYPE_CHECKING

from experiment.cli._loader import create_app

if TYPE_CHECKING:
    from experiment.__main__ import app as app

__all__ = ["app", "create_app"]


def __getattr__(name: str):
    """Load the public app from the entry point only when requested."""
    if name == "app":
        from experiment.__main__ import app

        return app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

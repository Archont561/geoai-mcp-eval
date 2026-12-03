"""Composition root and entry point for ``python -m experiment``."""

from experiment.cli._loader import create_app

app = create_app()

if __name__ == "__main__":
    app()

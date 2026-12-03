"""Per-invocation Rich output configurations for the CLI."""

from dataclasses import dataclass, field

from rich.console import Console

from experiment.cli._presentation._registry import RendererRegistry
from experiment.cli._presentation.archive import render_archive_overview
from experiment.cli._presentation.scores import render_score_table
from experiment.cli._presentation.tasks import render_task_detail, render_tasks


def _standard_console() -> Console:
    return Console(highlight=False)


def _plain_console() -> Console:
    return Console(no_color=True, highlight=False, markup=False)


def _wide_console() -> Console:
    return Console(highlight=False, width=120)


def _default_registry() -> RendererRegistry:
    return RendererRegistry(
        (render_tasks, render_task_detail, render_archive_overview, render_score_table)
    )


@dataclass(frozen=True)
class CliOutput:
    """Injectable consoles with the CLI's distinct display policies."""

    standard: Console = field(default_factory=_standard_console)
    plain: Console = field(default_factory=_plain_console)
    wide: Console = field(default_factory=_wide_console)

    renderers: RendererRegistry = field(default_factory=_default_registry)

    def print(self, view: object) -> None:
        """Render a registered view using its assigned console policy."""
        registration = self.renderers.lookup(view)
        registration.render(getattr(self, registration.console), view)

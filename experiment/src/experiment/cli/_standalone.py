"""Supply option defaults when a command group is invoked on its own."""

from typer import _click as click
from typer.core import TyperGroup

from experiment.cli._context import CliContext
from experiment.cli._invocation_defaults import merge_default_maps
from experiment.cli._wiring import build_defaults
from experiment.services.config import ConfigError


class StandaloneGroup(TyperGroup):
    """Use supplied defaults without creating a context for a standalone group."""

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        if ctx.parent is None:
            try:
                defaults = ctx.obj.defaults if isinstance(ctx.obj, CliContext) else build_defaults()
            except ConfigError as exc:
                raise click.ClickException(str(exc)) from exc
            maps = defaults.as_default_map()
            group = maps["env"]["qgis"] if self.name == "qgis" else maps[self.name]
            ctx.default_map = merge_default_maps(group, ctx.default_map or {})
        return super().parse_args(ctx, args)

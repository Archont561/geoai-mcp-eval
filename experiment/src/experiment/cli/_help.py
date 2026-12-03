"""Render paired boolean flag defaults from the invocation's Click default map."""

from copy import copy

from typer import _click as click
from typer.core import TyperCommand, TyperOption


class InvocationCommand(TyperCommand):
    """Work around Typer's use of the static flag default when formatting help."""

    def format_help(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        command = copy(self)
        command.params = []
        for param in self.params:
            option = copy(param)
            if isinstance(option, TyperOption) and option.is_bool_flag and option.secondary_opts:
                option.default = param.get_default(ctx)
            command.params.append(option)
        super(InvocationCommand, command).format_help(ctx, formatter)

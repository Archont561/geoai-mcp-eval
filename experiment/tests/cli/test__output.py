"""Invocation-scoped output defaults and stream behavior."""

from __future__ import annotations

from io import StringIO

from hypothesis import given
from hypothesis import strategies as st
from rich.console import Console

from experiment.cli._output import CliOutput


@given(message=st.text(alphabet="abc123", max_size=30))
def test_output_policies_are_fresh_and_configured(message: str) -> None:
    first, second = CliOutput(), CliOutput()
    assert first.standard is not second.standard
    assert first.plain is not second.plain
    assert first.wide is not second.wide
    assert not first.standard.render_str("42").spans
    assert not first.plain.render_str("42").spans
    assert first.plain.no_color
    assert first.plain.render_str("[bold]abc[/bold]").plain == "[bold]abc[/bold]"
    assert first.wide.width == 120 and not first.wide.render_str("42").spans
    target = StringIO()
    injected = CliOutput(standard=Console(file=target, highlight=False))
    injected.standard.print(message)
    assert target.getvalue().rstrip("\n") == message


@given(terminal=st.booleans())
def test_console_terminal_detection_uses_its_stream(terminal: bool) -> None:
    class Stream(StringIO):
        def isatty(self) -> bool:
            return terminal

    console = Console(file=Stream(), highlight=False)
    assert console.is_terminal is terminal

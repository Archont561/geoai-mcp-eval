"""Renderer declarations and isolated exact-type dispatch."""

from dataclasses import dataclass
from io import StringIO

import pytest
from hypothesis import given
from hypothesis import strategies as st
from rich.console import Console

from experiment.cli._output import CliOutput
from experiment.cli._presentation._registry import RendererRegistry, renderer


@given(text=st.text(alphabet="abc123", max_size=30))
def test_explicit_registry_dispatch_and_isolation(text: str) -> None:
    @dataclass(frozen=True)
    class View:
        text: str

    @renderer(View, console="wide")
    def show(console: Console, view: View) -> None:
        console.print(view.text)

    stream = StringIO()
    registry = RendererRegistry((show,))
    output = CliOutput(wide=Console(file=stream, highlight=False), renderers=registry)
    output.print(View(text))
    assert stream.getvalue() == text + "\n"
    with pytest.raises(TypeError, match="no renderer for View"):
        CliOutput().print(View(text))
    with pytest.raises(ValueError, match="duplicate renderer for View"):
        RendererRegistry((show, show))


@given(value=st.integers())
def test_registry_requires_exact_registered_type(value: int) -> None:
    @renderer(int, console="plain")
    def show(console: Console, number: int) -> None:
        console.print(str(number))

    registry = RendererRegistry((show,))
    assert registry.lookup(value) is show
    with pytest.raises(TypeError, match="no renderer for bool"):
        registry.lookup(True)

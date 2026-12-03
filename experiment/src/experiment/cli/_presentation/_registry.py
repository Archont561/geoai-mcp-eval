"""Explicit, immutable registrations for typed CLI presentation."""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal

from rich.console import Console

ConsoleStyle = Literal["standard", "plain", "wide"]


@dataclass(frozen=True)
class Renderer[T]:
    """One type-specific renderer and its console policy."""

    view_type: type[T]
    console: ConsoleStyle
    render: Callable[[Console, T], None]


def renderer[T](
    view_type: type[T], *, console: ConsoleStyle
) -> Callable[[Callable[[Console, T], None]], Renderer[T]]:
    """Declare a renderer without mutating any registry during import."""

    def declare(function: Callable[[Console, T], None]) -> Renderer[T]:
        return Renderer(view_type, console, function)

    return declare


class RendererRegistry:
    """Resolve exactly registered view types; reject duplicates and unknown types."""

    def __init__(self, registrations: Iterable[Renderer[Any]]) -> None:
        entries: dict[type, Renderer[Any]] = {}
        for entry in registrations:
            if entry.view_type in entries:
                raise ValueError(f"duplicate renderer for {entry.view_type.__name__}")
            entries[entry.view_type] = entry
        self._entries: Mapping[type, Renderer[Any]] = MappingProxyType(entries)

    def lookup(self, value: object) -> Renderer[Any]:
        """Find a renderer for the exact runtime type of a view."""
        registration = self._entries.get(type(value))
        if registration is None:
            raise TypeError(f"no renderer for {type(value).__name__}")
        return registration

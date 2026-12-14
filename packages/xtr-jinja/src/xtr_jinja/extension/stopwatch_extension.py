"""The ``{% stopwatch %}`` tag, over the application's stopwatch."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_stopwatch import (
    Stopwatch,  # noqa: TC002 — read when the container evaluates the annotations
)

from .abstract_extension import AbstractExtension
from .stopwatch_tag import STOPWATCH_ATTRIBUTE, StopwatchTag

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    import jinja2.ext

__all__ = ["StopwatchExtension"]


@final
class StopwatchExtension(AbstractExtension):
    """Times sections of templates on the timeline the profiler shows.

    ::

        {% stopwatch 'product list' %}{% for product in products %}...{% endfor %}{% endstopwatch %}

    The tag is always there, so a template using it renders anywhere; it times only with a
    stopwatch, and while ``enabled`` — in debug mode, as the bundle wires it. Otherwise it
    compiles to what it encloses, at no cost.
    """

    __slots__ = ("_enabled", "_stopwatch")

    def __init__(self, stopwatch: Stopwatch | None, enabled: bool = True) -> None:
        """Time on ``stopwatch`` while ``enabled``; with ``None``, time nothing."""
        self._stopwatch = stopwatch
        self._enabled = enabled

    @override
    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        return (StopwatchTag,)

    @override
    def get_environment_attributes(self) -> Mapping[str, object]:
        return {STOPWATCH_ATTRIBUTE: self._stopwatch if self._enabled else None}

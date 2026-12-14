"""``{% stopwatch %}``: what a template renders, timed on the application's stopwatch."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Final, cast, final, override

import jinja2.ext
from jinja2 import nodes

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Generator

    from jinja2.parser import Parser
    from xtr_stopwatch import Stopwatch

__all__ = ["STOPWATCH_ATTRIBUTE", "TEMPLATE_CATEGORY", "StopwatchTag"]

STOPWATCH_ATTRIBUTE: Final = "xtr_jinja_stopwatch"
"""The environment attribute holding the stopwatch the tag times on; ``None`` times nothing."""

TEMPLATE_CATEGORY: Final = "template"
"""The category of the event a tag times."""


@final
class StopwatchTag(jinja2.ext.Extension):
    """``{% stopwatch 'name' %}...{% endstopwatch %}``: the event ``name`` spans what it encloses.

    The name is any expression. The event is started in the current section of the stopwatch
    and stopped once what the tag encloses is rendered, even when rendering it fails; a
    context timing nothing — no section open — is not timed. Without a stopwatch, the tag
    compiles to what it encloses alone.
    """

    tags = {"stopwatch"}  # noqa: RUF012 — the engine reads the tags from this class attribute

    @override
    def parse(self, parser: Parser) -> nodes.Node | list[nodes.Node]:
        """Read the name and what the tag encloses, timed only when there is a stopwatch.

        Raises:
            TemplateSyntaxError: When the tag names no event.
        """
        lineno = next(parser.stream).lineno
        name = parser.parse_expression()
        body = parser.parse_statements(("name:endstopwatch",), drop_needle=True)
        if vars(self.environment).get(STOPWATCH_ATTRIBUTE) is None:
            return body
        return nodes.CallBlock(self.call_method("time", [name]), [], [], body, lineno=lineno)

    def time(self, name: str, caller: Callable[[], str | Awaitable[str]]) -> str | Awaitable[str]:
        """Return what ``caller`` renders, timed as ``name``: what a tag compiles to.

        A template compiled while a stopwatch was set may be loaded from the compiled-template
        cache by an environment without one; it then renders what the tag encloses, untimed.
        """
        stopwatch = cast("Stopwatch | None", vars(self.environment).get(STOPWATCH_ATTRIBUTE))
        if stopwatch is None:
            return caller()
        if self.environment.is_async:
            # An async environment's caller renders into an awaitable.
            return _timed_async(stopwatch, name, cast("Callable[[], Awaitable[str]]", caller))
        with _timed(stopwatch, name):
            return caller()


async def _timed_async(
    stopwatch: Stopwatch, name: str, caller: Callable[[], Awaitable[str]]
) -> str:
    with _timed(stopwatch, name):
        return await caller()


@contextmanager
def _timed(stopwatch: Stopwatch, name: str) -> Generator[None]:
    """Time the block as the event ``name``, when the calling context times anything."""
    if not stopwatch.has_open_section():
        yield
        return
    event = stopwatch.start(name, TEMPLATE_CATEGORY)
    try:
        yield
    finally:
        _ = event.stop()

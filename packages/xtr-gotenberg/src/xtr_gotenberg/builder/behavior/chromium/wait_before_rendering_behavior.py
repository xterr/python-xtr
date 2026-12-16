"""What Chromium waits for once the page loads, before rendering it."""

from __future__ import annotations

import re
from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["WaitBeforeRenderingBehavior"]

_WAIT_DELAY: Final = "waitDelay"
_WAIT_FOR_EXPRESSION: Final = "waitForExpression"
_WAIT_FOR_SELECTOR: Final = "waitForSelector"
_WAIT_FOR_WINDOW_STATUS: Final = "waitForWindowStatus"

# A duration as Gotenberg reads one: numbers, each with its unit, or a bare zero. Both the
# micro sign and the Greek mu spell microseconds.
_DURATION: Final = re.compile(r"0|(?:(?:\d+(?:\.\d*)?|\.\d+)(?:ns|us|µs|μs|ms|s|m|h))+")


class WaitBeforeRenderingBehavior(BuilderInterface, ABC):
    """What Chromium waits for before rendering a page that finishes itself with scripts.

    A chart drawn once its data arrives, a font swapped in late: rendering at once would
    miss them. Each wait is sent as text, ``waitDelay`` and the three ``waitFor*`` fields; an
    empty one is not sent, so Chromium does not wait for it.
    """

    @configuration_node
    def wait_delay(self, delay: str) -> Self:
        """Give how long to wait once the page loaded.

        Args:
            delay: A duration as Gotenberg reads one: ``2s``, ``500ms``, ``1m30s``. It must be
                shorter than the server's own timeout, or Gotenberg answers 400.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``delay`` is no such duration.
        """
        if delay and _DURATION.fullmatch(delay) is None:
            raise InvalidBuilderConfigurationError(
                f"A wait delay is a duration such as '2s' or '500ms' (units h, m, s, ms, us, "
                f"ns); {delay!r} given"
            )
        return self._set_wait(_WAIT_DELAY, delay)

    @configuration_node
    def wait_for_expression(self, expression: str) -> Self:
        """Give a JavaScript expression to wait for, until it returns true.

        Args:
            expression: Such as ``window.ready === true``.

        Returns:
            This builder.
        """
        return self._set_wait(_WAIT_FOR_EXPRESSION, expression)

    @configuration_node
    def wait_for_selector(self, selector: str) -> Self:
        """Give a CSS selector to wait for, until an element it matches is visible.

        Args:
            selector: Such as ``#chart.ready``.

        Returns:
            This builder.
        """
        return self._set_wait(_WAIT_FOR_SELECTOR, selector)

    @configuration_node
    def wait_for_window_status(self, status: str) -> Self:
        """Give the value to wait for ``window.status`` to equal.

        Args:
            status: The value the page sets once it is ready.

        Returns:
            This builder.
        """
        return self._set_wait(_WAIT_FOR_WINDOW_STATUS, status)

    def _set_wait(self, field: str, value: str) -> Self:
        """Send ``value`` as ``field``; empty, leave the field out."""
        if value:
            self.get_body_bag().set(field, value)
        else:
            self.get_body_bag().unset(field)
        return self

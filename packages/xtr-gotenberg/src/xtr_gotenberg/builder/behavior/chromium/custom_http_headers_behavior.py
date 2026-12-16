"""The HTTP headers Chromium sends with the requests a page makes."""

from __future__ import annotations

from abc import ABC
from collections.abc import Mapping
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node

__all__ = ["CustomHttpHeadersBehavior"]

_EXTRA_HTTP_HEADERS: Final = "extraHttpHeaders"
_USER_AGENT: Final = "userAgent"


class CustomHttpHeadersBehavior(BuilderInterface, ABC):
    """Headers Chromium adds to the requests the page makes, and the ``User-Agent`` it sends.

    The extra headers go as the ``extraHttpHeaders`` JSON object — a value ending in
    ``;scope=<regex>`` is sent only to the URLs the regex matches — and the user agent as
    ``userAgent``.
    """

    @configuration_node
    def extra_http_headers(self, headers: Mapping[str, str]) -> Self:
        """Give the headers Chromium adds to the page's requests, in place of any given before.

        Args:
            headers: Each header's name and value, copied now. None at all adds none.

        Returns:
            This builder.
        """
        if headers:
            self.get_body_bag().set(_EXTRA_HTTP_HEADERS, dict(headers))
        else:
            self.get_body_bag().unset(_EXTRA_HTTP_HEADERS)
        return self

    @configuration_node
    def user_agent(self, user_agent: str) -> Self:
        """Give the ``User-Agent`` Chromium sends in place of its own.

        Args:
            user_agent: The header's value. Empty, Chromium sends its own.

        Returns:
            This builder.
        """
        if user_agent:
            self.get_body_bag().set(_USER_AGENT, user_agent)
        else:
            self.get_body_bag().unset(_USER_AGENT)
        return self

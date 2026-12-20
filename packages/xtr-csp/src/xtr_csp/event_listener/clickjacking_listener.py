"""Responses say whether other sites may show their page in a frame."""

from __future__ import annotations

import re

# The container reads the constructor's annotations when it checks the arguments the
# bundle gives it, so the types they name stay importable here.
from collections.abc import Mapping  # noqa: TC003 -- read at runtime, as above
from typing import TYPE_CHECKING, Final, Literal, final

if TYPE_CHECKING:
    from xtr_http_kernel import ResponseEvent

__all__ = ["ClickjackingListener"]

_HEADER: Final = "X-Frame-Options"
_ALLOW: Final = "ALLOW"


@final
class ClickjackingListener:
    """Sends ``X-Frame-Options`` on the pages under the configured paths.

    A page another site frames can be overlaid with that site's content,
    tricking a user into clicking what they cannot see. Each path pattern —
    a regular expression searched in the request's path — maps to what a
    page under it allows; the first pattern matching wins. ``DENY`` refuses
    every frame, ``SAMEORIGIN`` allows the application's own pages, and
    ``ALLOW`` sends nothing, so any site may frame it. A response already
    carrying the header keeps its own.
    """

    __slots__ = ("_paths",)

    def __init__(self, paths: Mapping[str, Literal["DENY", "SAMEORIGIN", "ALLOW"]]) -> None:
        """Frame the pages under each pattern of ``paths`` as it says, the first match winning."""
        self._paths = tuple((re.compile(pattern), option) for pattern, option in paths.items())

    def on_response(self, event: ResponseEvent) -> None:
        """Send what the first pattern matching the request's path allows, unless already sent."""
        if _HEADER in event.headers:
            return
        path = event.request.get_uri().get_path()
        option = next((option for pattern, option in self._paths if pattern.search(path)), _ALLOW)
        if option != _ALLOW:
            event.headers[_HEADER] = option

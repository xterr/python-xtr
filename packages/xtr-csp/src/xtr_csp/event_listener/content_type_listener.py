"""Responses forbid the browser to guess their media type."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

if TYPE_CHECKING:
    from xtr_http_kernel import ResponseEvent

__all__ = ["ContentTypeListener"]

_HEADER: Final = "X-Content-Type-Options"


@final
class ContentTypeListener:
    """Sends ``X-Content-Type-Options: nosniff`` on every response.

    A browser left to guess a response's media type can take an uploaded text
    file for a script and run it. With the header it uses the type the
    response states, and refuses a script or stylesheet stated as anything
    else. A response already carrying the header keeps its own.
    """

    __slots__ = ()

    def on_response(self, event: ResponseEvent) -> None:
        """Forbid guessing the response's media type, unless it says otherwise."""
        if _HEADER not in event.headers:
            event.headers[_HEADER] = "nosniff"

"""Response events built by hand, for listeners tested alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

from starlette.datastructures import MutableHeaders
from xtr_http_kernel import ResponseEvent
from xtr_http_message import ServerRequest

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["response_event"]


def response_event(
    uri: str = "https://shop.example.com/books",
    *,
    status: int = 200,
    headers: Mapping[str, str] | None = None,
) -> ResponseEvent:
    """Return the event announcing a ``status`` response to a GET of ``uri``, with ``headers``."""
    outgoing = MutableHeaders()
    for name, value in (headers or {}).items():
        outgoing[name] = value
    return ResponseEvent(ServerRequest("GET", uri), {}, status, outgoing)

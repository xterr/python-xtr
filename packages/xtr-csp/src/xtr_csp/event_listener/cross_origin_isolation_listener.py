"""Responses say how their page shares its browsing context and resources with other origins."""

from __future__ import annotations

import re

# The container reads the constructor's annotations when it checks the arguments the
# bundle gives it, so the types they name stay importable here.
from collections.abc import Mapping  # noqa: TC003 -- read at runtime, as above
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_http_kernel import ResponseEvent

__all__ = ["CrossOriginIsolationListener"]


@final
class CrossOriginIsolationListener:
    """Sends the cross-origin policies of the pages under the configured paths.

    The embedder policy (``Cross-Origin-Embedder-Policy``) says which
    cross-origin resources a page may load, the opener policy
    (``Cross-Origin-Opener-Policy``) whether a page of another origin shares
    its browsing context, and the resource policy
    (``Cross-Origin-Resource-Policy``) which sites may load the response. A
    page under both a strict embedder and opener policy is isolated, and gets
    what a browser keeps from every other page, such as memory shared between
    workers. Either of the first two may be sent ``-Report-Only`` instead, to
    learn what it would block before it does.

    Each path pattern — a regular expression searched in the request's path —
    maps to the headers a page under it is sent; the first pattern matching
    wins. A header the response already carries is kept, the others written.
    """

    __slots__ = ("_paths",)

    def __init__(self, paths: Mapping[str, Mapping[str, str]]) -> None:
        """Send each pattern's headers, each name mapped to its value, the first match winning."""
        self._paths = tuple(
            (re.compile(pattern), dict(headers)) for pattern, headers in paths.items()
        )

    def on_response(self, event: ResponseEvent) -> None:
        """Send the headers of the first pattern matching the request's path."""
        path = event.request.get_uri().get_path()
        for pattern, headers in self._paths:
            if pattern.search(path):
                for name, value in headers.items():
                    if name not in event.headers:
                        event.headers[name] = value
                return

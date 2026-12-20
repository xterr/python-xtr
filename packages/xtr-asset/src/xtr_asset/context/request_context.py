"""Where the request being served was sent to, as asset URLs need to know it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_dependency_injection.exception import FastapiIntegrationError

# The one import of the container's web-framework integration in this package:
# nothing else here needs a request, so everything else works without one.
from xtr_dependency_injection.integration.fastapi import current_connection

from .context_interface import ContextInterface

if TYPE_CHECKING:
    from starlette.requests import HTTPConnection

__all__ = ["RequestContext"]

_SECURE_SCHEMES: Final = frozenset({"https", "wss"})
"""The schemes of a connection a browser treats as secure: TLS, for a request or a socket."""


@final
class RequestContext(ContextInterface):
    """Reads where the application is served from off the connection being served.

    The connection is read at every question and never kept, so one instance
    answers for every request at once, and holds no request after it is over.
    What is read is the connection itself, as the server described it — never
    the request's body, which nothing here needs.

    With no connection to read — a console command, a worker, an email rendered
    in the background, a unit of work with no request in it, a route that asks
    the container for nothing — the questions go to the context given as the
    fallback instead, which says where the application is served from when no
    request does.
    """

    __slots__ = ("_fallback",)

    def __init__(self, fallback: ContextInterface) -> None:
        """Read the connection being served, or ask ``fallback`` when there is none.

        Args:
            fallback: What answers outside a request; usually a
                :class:`~xtr_asset.context.NullContext` holding the
                application's public address.
        """
        self._fallback = fallback

    @override
    async def base_path(self) -> str:
        """Return the path the application is served under.

        That is where the application itself is served from: inside an
        application mounted under another one, the path of the outermost, as
        the web framework reckons the base of every URL — so an asset URL does
        not take on the mount of whichever route renders it.
        """
        connection = _served_connection()
        if connection is None:
            return await self._fallback.base_path()
        scope = connection.scope
        # The server describes a connection as an untyped mapping; the ASGI
        # specification makes the root path a string.
        return cast("str", scope.get("app_root_path", scope.get("root_path", "")))

    @override
    async def is_secure(self) -> bool:
        """Return whether the connection being served came over TLS."""
        connection = _served_connection()
        if connection is None:
            return await self._fallback.is_secure()
        return connection.scope.get("scheme") in _SECURE_SCHEMES


def _served_connection() -> HTTPConnection | None:
    """Return the connection being served, or ``None`` when nothing is being served here."""
    try:
        return current_connection()
    except FastapiIntegrationError:
        # Raised only for the absence of a served connection: outside any request,
        # or in one whose route has not asked the container for anything yet.
        return None

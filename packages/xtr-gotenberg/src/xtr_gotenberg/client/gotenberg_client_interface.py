"""What sends a builder's request to the Gotenberg server."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface

    from xtr_gotenberg.builder.payload import Payload
    from xtr_gotenberg.value_object.health_status import HealthStatus
    from xtr_gotenberg.value_object.version import Version

__all__ = ["GotenbergClientInterface"]


@runtime_checkable
class GotenbergClientInterface(Protocol):
    """Sends what a builder collected to a route of the Gotenberg server.

    A builder says *what* is sent: the route, and a :class:`Payload` holding the form fields,
    the files and the headers. *How* it is sent is the client's alone: as
    ``multipart/form-data`` whatever the form holds — Gotenberg reads no other kind — with
    an answer read once, straight off the network and kept nowhere, and with neither body
    kept by a client that traces. A builder therefore never deals with a boundary, a buffer
    or a trace.
    """

    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        """Post ``payload`` to ``endpoint`` and return the answer as it starts to arrive.

        Args:
            endpoint: The route, relative to the server's base URI: ``forms/pdf/merge``.
            payload: The form fields, the files and the headers to send.

        Returns:
            The answer, its body not read yet.
        """
        ...

    async def health(self) -> HealthStatus:
        """Ask the server whether it can make documents.

        A server that is down says so, and that is an answer rather than a failure.

        Returns:
            The health the server reports.
        """
        ...

    async def version(self) -> Version:
        """Ask the server which Gotenberg release it runs.

        Returns:
            The release the server reports.
        """
        ...

"""A Gotenberg client that sends nothing and keeps what it was asked to send."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_http_client import MockResponse

from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.value_object.health_status import HealthStatus
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface

    from xtr_gotenberg.builder import Payload

__all__ = ["RecordingClient"]


@final
class RecordingClient(GotenbergClientInterface):
    """Keeps every call it was asked to make, and answers each with the same response.

    The response, the health and the version are only ever handed back, so a test tells by
    identity that what it called passed on the answer it was given.
    """

    def __init__(self) -> None:
        self.response: HttpResponseInterface = MockResponse(b"%PDF-1.7")
        self.health_status: HealthStatus = HealthStatus(up=True, details={})
        self.server_version: Version = Version.parse("9.14.0")
        self.calls: list[tuple[str, Payload]] = []

    @override
    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        self.calls.append((endpoint, payload))
        return self.response

    @override
    async def health(self) -> HealthStatus:
        return self.health_status

    @override
    async def version(self) -> Version:
        return self.server_version

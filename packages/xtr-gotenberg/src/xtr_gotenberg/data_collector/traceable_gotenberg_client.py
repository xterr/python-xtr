"""A Gotenberg client that notes, for the profiled request, every call made through it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import MonotonicClock
from xtr_http_kernel.data_collector import clone_var

from xtr_gotenberg._url_masking import masked_urls
from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.result._content_disposition import file_name_in

from ._builders import BUILDERS_BY_ROUTE
from ._masking import masked_fields, masked_headers
from .traced_call import TracedCall

if TYPE_CHECKING:
    from xtr_clock import ClockInterface, DatePoint
    from xtr_http_client_contracts import HttpResponseInterface
    from xtr_http_kernel.data_collector import RequestTrace
    from xtr_stopwatch import Stopwatch, StopwatchEvent

    from xtr_gotenberg.builder.payload import Payload
    from xtr_gotenberg.value_object.health_status import HealthStatus
    from xtr_gotenberg.value_object.version import Version

__all__ = ["TraceableGotenbergClient"]

_CATEGORY: Final = "gotenberg.generate"
_DISPOSITION: Final = "Content-Disposition"
_CONTENT_TYPE: Final = "Content-Type"
_CONTENT_LENGTH: Final = "Content-Length"
_VERSION: Final = "Gotenberg-Version"
_MS_PER_SECOND: Final = 1000.0


@final
class TraceableGotenbergClient(GotenbergClientInterface):
    """Sends through another client, noting each call into the trace of the profiled request.

    What is noted is the builder sending to the route, the route, and the form fields and the
    headers sent — every credential masked, a file by its name alone — then, once Gotenberg
    answers, the status, the name of the file, its type, its announced length and the
    server's release, and how long the answer took; or what the call raised, which goes on
    unchanged. The answer's body is never read: it is the caller's, read once.

    The time is a ``gotenberg.generate`` event of the stopwatch where the request opened a
    section, so the call shows on the request's timeline too; anywhere else it is read off
    the clock. Outside a profiled request nothing is noted, and the client does no more than
    forward the call; asking the server's health or version is forwarded, never noted.
    """

    __slots__ = ("_client", "_clock", "_stopwatch", "_trace")

    def __init__(
        self,
        client: GotenbergClientInterface,
        trace: RequestTrace[TracedCall],
        stopwatch: Stopwatch | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Forward to ``client``, noting each call of a profiled request into ``trace``.

        Args:
            client: The client every call is made through.
            trace: Where each call of a profiled request is noted.
            stopwatch: Where each call is timed while the request has a section open, so it
                shows on the request's timeline. ``None`` times every call on ``clock``.
            clock: What a call is timed with when not on the stopwatch;
                :class:`~xtr_clock.MonotonicClock` by default, as a wall clock may jump in
                the middle of one.
        """
        self._client = client
        self._trace = trace
        self._stopwatch = stopwatch
        self._clock: ClockInterface = clock if clock is not None else MonotonicClock()

    @override
    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        """Make the call through the wrapped client, noting it when the request is profiled.

        Returns:
            The answer of the wrapped client, its body not read.
        """
        if not self._trace.is_recording():
            return await self._client.call(endpoint, payload)
        builder = BUILDERS_BY_ROUTE.get(endpoint)
        traced = TracedCall(
            builder,
            endpoint,
            clone_var(masked_fields(payload.body)),
            tuple(masked_headers(payload.headers)),
        )
        self._trace.record(traced)
        # Named after its place in the request, so two calls of one builder are two events.
        event = self._started(f"{builder or endpoint} #{len(self._trace.entries())}")
        started = self._clock.now()
        try:
            response = await self._client.call(endpoint, payload)
        except BaseException as error:
            # The error itself goes on as it is; what the profile keeps of it is masked, as a
            # transfer error quotes the URL it failed on.
            traced.error = {"class": _qualified_name(error), "message": masked_urls(str(error))}
            raise
        finally:
            traced.duration_ms = self._elapsed_ms(event, started)
        _settle(traced, response)
        return response

    @override
    async def health(self) -> HealthStatus:
        """Ask the wrapped client for the server's health."""
        return await self._client.health()

    @override
    async def version(self) -> Version:
        """Ask the wrapped client for the server's release."""
        return await self._client.version()

    def _started(self, name: str) -> StopwatchEvent | None:
        """Start the call's event, where the request opened a section of the stopwatch."""
        # A context nobody times in — a worker's loop, a command — accumulates no events.
        if self._stopwatch is None or not self._stopwatch.has_open_section():
            return None
        return self._stopwatch.start(name, _CATEGORY)

    def _elapsed_ms(self, event: StopwatchEvent | None, started: DatePoint) -> float:
        if event is None:
            return (self._clock.now() - started).total_seconds() * _MS_PER_SECOND
        return event.stop().get_duration()


def _settle(traced: TracedCall, response: HttpResponseInterface) -> None:
    """Note what the head of Gotenberg's answer tells; its body is left to the caller."""
    traced.status = response.get_status_code()
    traced.file_name = file_name_in(response.get_header_line(_DISPOSITION))
    traced.content_type = response.get_header_line(_CONTENT_TYPE) or None
    length = response.get_header_line(_CONTENT_LENGTH).strip()
    traced.size = int(length) if length.isascii() and length.isdigit() else None
    traced.gotenberg_version = response.get_header_line(_VERSION).strip() or None


def _qualified_name(value: object) -> str:
    kind = type(value)
    return f"{kind.__module__}.{kind.__qualname__}"

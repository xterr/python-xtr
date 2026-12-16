"""Every call the profiled request made to Gotenberg."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_http_kernel.data_collector import RequestTrace

if TYPE_CHECKING:
    from xtr_http_kernel.data_collector import ProfiledRequest

    from .traced_call import TracedCall

__all__ = ["GotenbergDataCollector"]

_NAME: Final = "gotenberg"


@final
class GotenbergDataCollector:
    """Keeps the calls the request made to Gotenberg, read off the trace a traced client fills.

    The collector owns the trace and starts it as each profiled request arrives; a
    :class:`~xtr_gotenberg.data_collector.TraceableGotenbergClient` built on :attr:`trace`
    notes each call into it. The trace is read once the response has left too, so a document
    made while the body streamed, or answered only then, is there with its answer.
    """

    __slots__ = ("_trace",)

    def __init__(self) -> None:
        """Start with a trace of its own, empty in every request until one begins."""
        self._trace: RequestTrace[TracedCall] = RequestTrace("gotenberg_calls")

    @property
    def name(self) -> str:
        """``"gotenberg"``."""
        return _NAME

    @property
    def trace(self) -> RequestTrace[TracedCall]:
        """The trace a traced client notes each call into."""
        return self._trace

    def begin_request(self) -> None:
        """Start recording the request that just arrived."""
        self._trace.begin()

    def collect(self, profiled: ProfiledRequest) -> dict[str, object]:
        """Return the calls made so far; the rest follows once the response has left."""
        del profiled
        return self._read()

    def late_collect(self, data: dict[str, object], profiled: ProfiledRequest) -> dict[str, object]:
        """Return every call the request made, with the answers that arrived since."""
        del data, profiled
        return self._read()

    def _read(self) -> dict[str, object]:
        calls = self._trace.entries()
        return {
            "calls": [call.to_data() for call in calls],
            "count": len(calls),
            "failed": sum(1 for call in calls if call.error is not None),
            "duration_ms": sum(call.duration_ms or 0.0 for call in calls),
            "size": sum(call.size or 0 for call in calls),
        }

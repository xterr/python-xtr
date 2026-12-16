"""The profiler's gotenberg panel: every call a profiled request made to Gotenberg.

:class:`TraceableGotenbergClient` wraps the Gotenberg client and notes each call — the
builder, the route, the form fields and headers sent with every credential masked, and the
status, file name, type, size, server release and time of the answer — into the trace
:class:`GotenbergDataCollector` owns and reads back. Needs xtr-http-kernel, whose profiler the
collector plugs into, and with it xtr-clock and xtr-stopwatch; the bundle registers both only
while that profiler is on.
"""

from __future__ import annotations

from .gotenberg_data_collector import GotenbergDataCollector
from .traceable_gotenberg_client import TraceableGotenbergClient
from .traced_call import TracedCall

__all__ = ["GotenbergDataCollector", "TraceableGotenbergClient", "TracedCall"]

"""The gotenberg profiler panel, registered while the http kernel profiles requests.

Nothing here imports xtr-http-kernel until its bundle is active with its profiler on, which
proves it installed — and, with it, xtr-clock and xtr-stopwatch, which the traced client
times each call with. The factory's annotations name those packages' classes, so they are
written onto it once they are imported, for the container to read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import bundle_active, named_factory

from xtr_gotenberg.client import GotenbergClient, GotenbergClientInterface

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["register_profiler"]

_NAME: Final = "gotenberg"
_TEMPLATE: Final = "@gotenberg/collector/gotenberg.html.j2"
_PRIORITY: Final = 245


def register_profiler(services: ServiceConfigurator, builder: ContainerBuilder) -> None:
    """Register the panel and trace the Gotenberg client into it, when requests are profiled.

    Called once the client is registered and :class:`GotenbergClientInterface` names it: that
    name then names the traced client instead, which sends through the one registered. Every
    builder, the version check and the health check go through the traced client, and an
    application that never profiles has nothing in their way.
    """
    if not _profiling(builder):
        return
    # Imported once profiling is known to be on, which proves xtr-http-kernel installed, and
    # with it xtr-stopwatch.
    from xtr_http_kernel.data_collector import DATA_COLLECTOR_TAG  # noqa: PLC0415
    from xtr_stopwatch import Stopwatch  # noqa: PLC0415

    from xtr_gotenberg.data_collector import (  # noqa: PLC0415 — needs xtr-http-kernel
        GotenbergDataCollector,
        TraceableGotenbergClient,
    )

    def traceable_gotenberg_client(
        gotenberg_client: GotenbergClient,
        collector: GotenbergDataCollector,
        stopwatch: Stopwatch,
    ) -> TraceableGotenbergClient:
        # The http kernel registers a stopwatch whenever it profiles, so there is always one.
        return TraceableGotenbergClient(gotenberg_client, collector.trace, stopwatch)

    traceable_gotenberg_client.__annotations__ = {
        "gotenberg_client": GotenbergClient,
        "collector": GotenbergDataCollector,
        "stopwatch": Stopwatch,
        "return": TraceableGotenbergClient,
    }

    _ = services.set(GotenbergDataCollector).add_tag(
        DATA_COLLECTOR_TAG, name=_NAME, template=_TEMPLATE, priority=_PRIORITY
    )
    _ = services.set(named_factory(traceable_gotenberg_client, "gotenberg_traceable_client"))
    # The client is a class only it can stand in for, so the traced one is not its decorator:
    # it takes over the interface's name instead.
    builder.remove_alias(GotenbergClientInterface)
    services.alias(GotenbergClientInterface, TraceableGotenbergClient)


def _profiling(builder: ContainerBuilder) -> bool:
    """Tell whether the http kernel's bundle is active with its profiler on."""
    if not bundle_active(builder, "http_kernel"):
        return False
    # xtr-http-kernel is optional; its bundle being active proves it installed.
    from xtr_http_kernel.bundle import profiling_active  # noqa: PLC0415

    return profiling_active(builder)

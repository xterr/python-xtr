"""The asset profiler panel, registered while the http kernel profiles requests.

Nothing here imports xtr-http-kernel until its bundle is active with its profiler on, which
proves it installed. The decorators' annotations name the panel's classes, which need it, so
they are written onto them once those are imported, for the container to read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Final

from xtr_dependency_injection import AutowireDecorated, bundle_active, named_factory

from xtr_asset.entry.entry_tag_renderer import EntryTagRenderer
from xtr_asset.packages import Packages

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["register_profiler"]

_NAME: Final = "asset"
_TEMPLATE: Final = "@asset/collector/asset.html.j2"
_PRIORITY: Final = 240


def register_profiler(services: ServiceConfigurator, builder: ContainerBuilder) -> None:
    """Register the panel, and trace the registry and the entry tag renderer into it.

    Only while requests are profiled: the traced registry and renderer then decorate the
    ones registered, so whatever asks for either — the template functions, the commands —
    gets the traced one, and an application that never profiles has nothing in their way.
    """
    if not _profiling(builder):
        return
    # Imported once profiling is known to be on, which proves xtr-http-kernel installed.
    from xtr_http_kernel.data_collector import DATA_COLLECTOR_TAG  # noqa: PLC0415 — optional peer

    from xtr_asset.data_collector import (  # noqa: PLC0415 — optional peer: needs xtr-http-kernel
        AssetDataCollector,
        TraceableEntryTagRenderer,
        TraceablePackages,
    )

    def traceable_packages(packages: Packages, collector: AssetDataCollector) -> TraceablePackages:
        return TraceablePackages(packages, collector.lookups)

    traceable_packages.__annotations__ = {
        "packages": Annotated[Packages, AutowireDecorated()],
        "collector": AssetDataCollector,
        "return": TraceablePackages,
    }

    def traceable_entry_tag_renderer(
        renderer: EntryTagRenderer, collector: AssetDataCollector
    ) -> TraceableEntryTagRenderer:
        return TraceableEntryTagRenderer(renderer, collector.rendered_entries)

    traceable_entry_tag_renderer.__annotations__ = {
        "renderer": Annotated[EntryTagRenderer, AutowireDecorated()],
        "collector": AssetDataCollector,
        "return": TraceableEntryTagRenderer,
    }

    _ = services.set(AssetDataCollector).add_tag(
        DATA_COLLECTOR_TAG, name=_NAME, template=_TEMPLATE, priority=_PRIORITY
    )
    _ = services.set(
        named_factory(traceable_packages, "asset_traceable_packages")
    ).set_decorated_service(Packages)
    _ = services.set(
        named_factory(traceable_entry_tag_renderer, "asset_traceable_entry_tag_renderer")
    ).set_decorated_service(EntryTagRenderer)


def _profiling(builder: ContainerBuilder) -> bool:
    """Tell whether the http kernel's bundle is active with its profiler on."""
    if not bundle_active(builder, "http_kernel"):
        return False
    # xtr-http-kernel is optional; its bundle being active proves it installed.
    from xtr_http_kernel.bundle import profiling_active  # noqa: PLC0415 — optional peer

    return profiling_active(builder)

"""The ``jinja`` profiler panel, registered while the http kernel profiles requests.

Imported only once the http kernel's bundle is active with its profiler on, which proves
xtr-http-kernel installed — and, with it, xtr-stopwatch.
"""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import (
    ContainerBuilder,
    Definition,
    Origin,
    ServiceConfigurator,
    named_factory,
)
from xtr_http_kernel.data_collector import DATA_COLLECTOR_TAG
from xtr_stopwatch import Stopwatch

from xtr_jinja.data_collector import JinjaDataCollector
from xtr_jinja.profiler import ProfileRecorder, ProfilerExtension

from .environment_pass import EXTENSION_TAG

__all__ = ["process_profiler", "register_profiler"]

_NAME: Final = "jinja"
_TEMPLATE: Final = "@jinja/collector/jinja.html.j2"
_PRIORITY: Final = 257
_ORIGIN: Final = Origin("bundle", "jinja")


def register_profiler(services: ServiceConfigurator) -> None:
    """Register the panel's collector, and the extension profiled templates record through."""
    _ = services.set(JinjaDataCollector).add_tag(
        DATA_COLLECTOR_TAG, name=_NAME, template=_TEMPLATE, priority=_PRIORITY
    )
    _ = services.set(ProfilerExtension).add_tag(EXTENSION_TAG)


def process_profiler(builder: ContainerBuilder) -> None:
    """Register the recorder, timing each template on the stopwatch too when there is one.

    Registered once every bundle has loaded, so a stopwatch registered by any of them counts:
    each template then shows on the request's timeline as well.
    """

    def profile_recorder(stopwatch: Stopwatch | None = None) -> ProfileRecorder:
        return ProfileRecorder(stopwatch=stopwatch)

    # The container hands over what the annotations name: the stopwatch only when there is one.
    annotations: dict[str, object] = {"return": ProfileRecorder}
    if builder.has(Stopwatch):
        annotations["stopwatch"] = Stopwatch
    profile_recorder.__annotations__ = annotations
    definition = Definition(
        (ProfileRecorder, None),
        named_factory(profile_recorder, "jinja_profile_recorder"),
        "factory",
        "singleton",
        _ORIGIN,
    )
    _ = builder.set_definition(definition)

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_http_kernel.data_collector import DATA_COLLECTOR_TAG
from xtr_stopwatch import Stopwatch

from tests.support.builds import build_state, builder_of, definition_of, services_of
from xtr_jinja.bundle import EXTENSION_TAG
from xtr_jinja.bundle._profiler import process_profiler, register_profiler
from xtr_jinja.data_collector import JinjaDataCollector
from xtr_jinja.profiler import ProfileRecorder, ProfilerExtension

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import Definition
    from xtr_dependency_injection.builder.service_configurator import BuildState


def _registered() -> BuildState:
    state = build_state()
    register_profiler(services_of(state))
    return state


def test_the_collector_is_registered_as_the_jinja_panel() -> None:
    collector = definition_of(_registered(), JinjaDataCollector)

    assert collector.get_tag(DATA_COLLECTOR_TAG) == [
        {"name": "jinja", "template": "@jinja/collector/jinja.html.j2", "priority": 257}
    ]


def test_the_extension_profiled_templates_record_through_reaches_the_environment() -> None:
    extension = definition_of(_registered(), ProfilerExtension)

    assert extension.get_tag(EXTENSION_TAG) == [{}]


def _recorder(*, stopwatch: bool) -> Definition:
    """Process the profiler in a build holding a stopwatch when ``stopwatch``."""
    state = build_state()
    if stopwatch:
        _ = services_of(state).set(Stopwatch)
    process_profiler(builder_of(state))
    return definition_of(state, ProfileRecorder)


def test_with_a_stopwatch_the_recorder_times_each_template_on_it() -> None:
    assert _recorder(stopwatch=True).provider.__annotations__["stopwatch"] is Stopwatch


def test_without_a_stopwatch_the_recorder_is_handed_none() -> None:
    assert "stopwatch" not in _recorder(stopwatch=False).provider.__annotations__


def test_the_recorder_built_times_templates_on_the_stopwatch_handed_in() -> None:
    timing = Stopwatch()
    build = cast("Callable[..., ProfileRecorder]", _recorder(stopwatch=True).provider)

    recorder = build(stopwatch=timing)

    assert recorder._stopwatch is timing


def test_the_recorder_built_without_a_stopwatch_times_nothing_on_one() -> None:
    build = cast("Callable[..., ProfileRecorder]", _recorder(stopwatch=False).provider)

    assert build()._stopwatch is None

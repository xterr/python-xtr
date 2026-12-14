from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import jinja2
import pytest
from xtr_clock import MockClock
from xtr_http_kernel.data_collector import ProfiledRequest

from xtr_jinja.data_collector import JinjaDataCollector
from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.profiler import (
    ProfileRecorder,
    ProfilerExtension,
    ProfilingCodeGenerator,
    ProfilingTemplate,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio

_PROFILED = ProfiledRequest(cast("ServerRequestInterface", object()), 200, {}, {})

# A page extending a layout, including a template and calling a macro twice; ``tick(ms)``
# passes that much time on the recorder's clock.
_TEMPLATES = {
    "layout.html.j2": (
        "<title>{% block title %}Shop{% endblock %}</title>{% block body %}{% endblock %}"
    ),
    "page.html.j2": (
        '{% extends "layout.html.j2" %}{% from "macros.html.j2" import badge %}'
        '{% block body %}{{ tick(4) }}{% include "item.html.j2" %}'
        '{{ badge("new") }}{{ badge("sale") }}{% endblock %}'
    ),
    "item.html.j2": "{{ tick(2) }}<p>item</p>",
    "macros.html.j2": "{% macro badge(label) %}{{ tick(1) }}<b>{{ label }}</b>{% endmacro %}",
}


@pytest.fixture
def clock() -> MockClock:
    return MockClock("2026-01-01 00:00:00")


@pytest.fixture
def recorder(clock: MockClock) -> ProfileRecorder:
    return ProfileRecorder(clock)


@pytest.fixture
def collector(recorder: ProfileRecorder) -> JinjaDataCollector:
    return JinjaDataCollector(recorder)


@pytest.fixture
def environment(recorder: ProfileRecorder, clock: MockClock) -> jinja2.Environment:
    def tick(milliseconds: int) -> str:
        clock.sleep(milliseconds / 1000)
        return ""

    return create_environment(
        EnvironmentOptions(),
        jinja2.DictLoader(_TEMPLATES),
        [ProfilerExtension(recorder)],
        {"tick": tick},
        code_generator_class=ProfilingCodeGenerator,
        template_class=ProfilingTemplate,
    )


async def _render(environment: jinja2.Environment, name: str = "page.html.j2") -> str:
    return await environment.get_template(name).render_async()


def _outline(node: Mapping[str, object], depth: int = 0) -> list[str]:
    """Describe a collected tree: one line for each rendering, indented under its parent."""
    children = cast("list[Mapping[str, object]]", node["children"])
    named = node["name"] if node["kind"] == "template" else f"{node['template']}::{node['name']}"
    own = f"{'  ' * depth}{node['kind']} {named}"
    return [own, *(line for child in children for line in _outline(child, depth + 1))]


def _profile(data: Mapping[str, object]) -> Mapping[str, object]:
    return cast("Mapping[str, object]", data["profile"])


def test_it_is_named_jinja(collector: JinjaDataCollector) -> None:
    assert collector.name == "jinja"


async def test_outside_a_profiled_request_nothing_is_collected(
    collector: JinjaDataCollector, environment: jinja2.Environment
) -> None:
    _ = await _render(environment)

    data = collector.collect(_PROFILED)

    assert data == {
        "profile": None,
        "duration_ms": 0.0,
        "template_count": 0,
        "block_count": 0,
        "macro_count": 0,
        "templates": {},
    }


async def test_the_tree_of_what_the_request_rendered_is_collected(
    collector: JinjaDataCollector, environment: jinja2.Environment
) -> None:
    collector.begin_request()
    _ = await _render(environment)

    data = collector.collect(_PROFILED)

    assert _outline(_profile(data)) == [
        "root main::main",
        "  template page.html.j2",
        "    template macros.html.j2",
        "    template layout.html.j2",
        "      block layout.html.j2::title",
        "      block page.html.j2::body",
        "        template item.html.j2",
        "        macro macros.html.j2::badge",
        "        macro macros.html.j2::badge",
    ]


async def test_every_template_block_and_macro_rendered_is_counted(
    collector: JinjaDataCollector, environment: jinja2.Environment
) -> None:
    collector.begin_request()
    _ = await _render(environment)

    data = collector.collect(_PROFILED)

    assert (data["template_count"], data["block_count"], data["macro_count"]) == (4, 2, 2)


async def test_each_template_is_listed_with_how_many_times_it_rendered(
    collector: JinjaDataCollector, environment: jinja2.Environment
) -> None:
    collector.begin_request()
    _ = await _render(environment)
    _ = await _render(environment, "item.html.j2")

    data = collector.collect(_PROFILED)

    assert data["templates"] == {
        "page.html.j2": 1,
        "macros.html.j2": 1,
        "layout.html.j2": 1,
        "item.html.j2": 2,
    }


async def test_the_render_time_is_the_time_the_templates_took(
    collector: JinjaDataCollector, environment: jinja2.Environment, clock: MockClock
) -> None:
    collector.begin_request()
    _ = await _render(environment)
    clock.sleep(1)  # time the request spends outside its templates

    data = collector.collect(_PROFILED)

    page = cast("list[Mapping[str, object]]", _profile(data)["children"])[0]
    assert data["duration_ms"] == 8.0
    assert (page["duration"], page["self_duration"]) == (8.0, 0.0)


async def test_collecting_closes_the_request_where_it_stands(
    collector: JinjaDataCollector, clock: MockClock
) -> None:
    collector.begin_request()
    clock.sleep(0.5)

    data = collector.collect(_PROFILED)

    assert _profile(data)["ended"] == clock.now().timestamp() * 1000


async def test_what_renders_once_the_response_started_is_collected_late(
    collector: JinjaDataCollector, environment: jinja2.Environment
) -> None:
    collector.begin_request()
    data = collector.collect(_PROFILED)
    _ = await _render(environment, "item.html.j2")

    late = collector.late_collect(data, _PROFILED)

    assert late["templates"] == {"item.html.j2": 1}
    assert late["duration_ms"] == 2.0


def test_late_outside_a_profiled_request_what_was_collected_stands(
    collector: JinjaDataCollector,
) -> None:
    data: dict[str, object] = {"templates": {"page.html.j2": 1}}

    assert collector.late_collect(data, _PROFILED) is data


async def test_what_is_collected_is_plain_data(
    collector: JinjaDataCollector, environment: jinja2.Environment
) -> None:
    collector.begin_request()
    _ = await _render(environment)

    data = collector.collect(_PROFILED)

    assert json.loads(json.dumps(data)) == data

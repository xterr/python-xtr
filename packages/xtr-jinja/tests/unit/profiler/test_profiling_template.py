from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, NoReturn

import jinja2
import pytest

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import LogicError
from xtr_jinja.profiler import ProfilerExtension, ProfilingCodeGenerator, ProfilingTemplate
from xtr_jinja.template_renderer import TemplateRenderer

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping
    from pathlib import Path

    from xtr_jinja.profiler import Profile, ProfileRecorder

pytestmark = pytest.mark.anyio

type _Profiled = Callable[[Mapping[str, str]], jinja2.Environment]
type _Outline = Callable[[Profile], list[str]]

_LAYOUT = "<h1>{% block title %}Base{% endblock %}</h1>{% block body %}{% endblock %}"


def _descendants(profile: Profile) -> Iterator[Profile]:
    for child in profile.children:
        yield child
        yield from _descendants(child)


def _running(profile: Profile) -> list[str]:
    return [each.name for each in _descendants(profile) if each.ended is None]


def _compiles_nothing(*_arguments: object, **_options: object) -> NoReturn:
    message = "the template was compiled again instead of loaded from the cache"
    raise AssertionError(message)


# -- what is recorded -------------------------------------------------------------------------


async def test_a_rendered_template_is_recorded(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled({"page.html.j2": "Hello {{ name }}"})
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async(name="Ana")

    assert rendered == "Hello Ana"
    assert outline(root) == ["template page.html.j2"]


async def test_a_template_rendered_twice_is_recorded_twice(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    template = profiled({"page.html.j2": "Hello"}).get_template("page.html.j2")
    root = recorder.begin()

    _ = await template.render_async()
    _ = await template.render_async()

    assert outline(root) == ["template page.html.j2", "template page.html.j2"]


async def test_a_block_is_recorded_under_the_template_rendering_it(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled({"page.html.j2": "a{% block body %}b{% endblock %}c"})
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "abc"
    assert outline(root) == ["template page.html.j2", "  block page.html.j2::body"]


async def test_an_included_template_is_recorded_where_it_is_included(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "page.html.j2": '{% block body %}<{% include "partial.html.j2" %}>{% endblock %}',
            "partial.html.j2": "partial",
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "<partial>"
    assert outline(root) == [
        "template page.html.j2",
        "  block page.html.j2::body",
        "    template partial.html.j2",
    ]


async def test_a_template_included_without_the_context_is_recorded_as_it_renders(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "page.html.j2": '<{% include "partial.html.j2" without context %}>',
            "partial.html.j2": "partial",
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "<partial>"
    assert outline(root) == ["template page.html.j2", "  template partial.html.j2"]


async def test_an_extended_template_is_recorded_under_the_one_extending_it(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "layout.html.j2": _LAYOUT,
            "page.html.j2": (
                '{% extends "layout.html.j2" %}{% block body %}<p>Page</p>{% endblock %}'
            ),
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "<h1>Base</h1><p>Page</p>"
    assert outline(root) == [
        "template page.html.j2",
        "  template layout.html.j2",
        "    block layout.html.j2::title",
        "    block page.html.j2::body",
    ]


async def test_a_block_rendering_its_parent_records_the_parent_under_it(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "layout.html.j2": _LAYOUT,
            "page.html.j2": (
                '{% extends "layout.html.j2" %}{% block title %}{{ super() }} | Page{% endblock %}'
            ),
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "<h1>Base | Page</h1>"
    assert outline(root) == [
        "template page.html.j2",
        "  template layout.html.j2",
        "    block page.html.j2::title",
        "      block layout.html.j2::title",
        "    block layout.html.j2::body",
    ]


async def test_a_block_reaches_its_grandparent_through_every_level(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "layout.html.j2": "{% block title %}Base{% endblock %}",
            "section.html.j2": (
                '{% extends "layout.html.j2" %}'
                "{% block title %}{{ super() }} | Section{% endblock %}"
            ),
            "page.html.j2": (
                '{% extends "section.html.j2" %}{% block title %}{{ super() }} | Page{% endblock %}'
            ),
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "Base | Section | Page"
    assert outline(root) == [
        "template page.html.j2",
        "  template section.html.j2",
        "    template layout.html.j2",
        "      block page.html.j2::title",
        "        block section.html.j2::title",
        "          block layout.html.j2::title",
    ]


async def test_a_block_rendered_again_by_name_is_recorded_again(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {"page.html.j2": "{% block title %}Page{% endblock %} / {{ self.title() }}"}
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "Page / Page"
    assert outline(root) == [
        "template page.html.j2",
        "  block page.html.j2::title",
        "  block page.html.j2::title",
    ]


async def test_a_block_rendered_alone_is_recorded_without_its_template(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    renderer = TemplateRenderer(profiled({"page.html.j2": "a{% block body %}b{% endblock %}c"}))
    root = recorder.begin()

    rendered = await renderer.render_block("page.html.j2", "body")

    assert rendered == "b"
    assert outline(root) == ["block page.html.j2::body"]


async def test_a_block_rendered_alone_reaches_its_parent_and_records_it_under_it(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    renderer = TemplateRenderer(
        profiled(
            {
                "layout.html.j2": _LAYOUT,
                "page.html.j2": (
                    '{% extends "layout.html.j2" %}'
                    "{% block title %}{{ super() }} | Page{% endblock %}"
                ),
            }
        )
    )
    root = recorder.begin()

    rendered = await renderer.render_block("page.html.j2", "title")

    assert rendered == "Base | Page"
    assert outline(root) == ["block page.html.j2::title", "  block layout.html.j2::title"]


async def test_a_template_built_from_a_string_is_recorded_without_a_name(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    template = profiled({}).from_string("a{% block body %}b{% endblock %}")
    root = recorder.begin()

    _ = await template.render_async()

    assert outline(root) == ["template <template>", "  block <template>::body"]


async def test_a_template_loaded_from_the_compiled_cache_is_recorded(
    recorder: ProfileRecorder,
    outline: _Outline,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = "{% macro mark() %}*{% endmacro %}a{% block body %}{{ mark() }}{% endblock %}"

    def build() -> jinja2.Environment:
        return create_environment(
            EnvironmentOptions(cache_dir=str(tmp_path / "jinja")),
            jinja2.DictLoader({"page.html.j2": source}),
            [ProfilerExtension(recorder)],
            {},
            code_generator_class=ProfilingCodeGenerator,
            template_class=ProfilingTemplate,
        )

    _ = await build().get_template("page.html.j2").render_async()
    cached = build()
    monkeypatch.setattr(cached, "compile", _compiles_nothing)
    root = recorder.begin()

    rendered = await cached.get_template("page.html.j2").render_async()

    assert rendered == "a*"
    assert outline(root) == [
        "template page.html.j2",
        "  block page.html.j2::body",
        "    macro page.html.j2::mark",
    ]


async def test_an_overlay_of_a_profiled_environment_is_profiled_too(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    overlay = profiled({"page.html.j2": "a{% block body %}b{% endblock %}"}).overlay(
        undefined=jinja2.StrictUndefined
    )
    root = recorder.begin()

    rendered = await overlay.get_template("page.html.j2").render_async()

    assert rendered == "ab"
    assert outline(root) == ["template page.html.j2", "  block page.html.j2::body"]


def test_what_renders_a_block_stays_hashable_as_a_function_is(profiled: _Profiled) -> None:
    template = profiled({"page.html.j2": "{% block body %}b{% endblock %}"}).get_template(
        "page.html.j2"
    )

    assert {template.blocks["body"], template.blocks["body"]} == {template.blocks["body"]}


async def test_nothing_is_recorded_outside_a_profiled_request(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled({"page.html.j2": "a{% block body %}b{% endblock %}"})

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "ab"
    assert recorder.root() is None


async def test_every_one_of_many_macro_calls_is_recorded_under_the_block_making_it(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                "{% macro mark() %}*{% endmacro %}"
                "{% block body %}{% for _ in range(2000) %}{{ mark() }}{% endfor %}{% endblock %}"
            )
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    (page,) = root.children
    (body,) = page.children
    assert rendered == "*" * 2000
    assert (root.template_count, root.block_count, root.macro_count) == (1, 1, 2000)
    assert [each.name for each in body.children] == ["mark"] * 2000
    assert _running(root) == []


# -- how long it took -------------------------------------------------------------------------


async def test_a_rendering_is_timed_with_what_it_renders_and_without(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                '{{ tick(2) }}{% block body %}{{ tick(3) }}{% include "partial.html.j2" %}'
                "{% endblock %}{{ tick(1) }}"
            ),
            "partial.html.j2": "{{ tick(5) }}",
        }
    )
    root = recorder.begin()

    _ = await environment.get_template("page.html.j2").render_async()

    page, body, partial = _descendants(root)
    assert (page.duration, body.duration, partial.duration) == pytest.approx((11, 8, 5))
    assert (page.self_duration, body.self_duration, partial.self_duration) == pytest.approx(
        (3, 3, 5)
    )


# -- renderings that do not run to their end --------------------------------------------------


async def test_an_error_raised_while_rendering_closes_what_was_running(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "layout.html.j2": _LAYOUT,
            "page.html.j2": (
                '{% extends "layout.html.j2" %}'
                "{% block body %}{{ tick(3) }}{{ 1 // zero }}{% endblock %}"
            ),
        }
    )
    root = recorder.begin()

    with pytest.raises(ZeroDivisionError):
        _ = await environment.get_template("page.html.j2").render_async(zero=0)

    assert outline(root) == [
        "template page.html.j2",
        "  template layout.html.j2",
        "    block layout.html.j2::title",
        "    block page.html.j2::body",
    ]
    assert _running(root) == []
    assert [each.duration for each in root.children] == pytest.approx([3])


async def test_a_stream_abandoned_early_closes_what_was_running(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled({"page.html.j2": "a{% block body %}b{{ tick(2) }}c{% endblock %}d"})
    root = recorder.begin()
    stream = environment.get_template("page.html.j2").generate_async()
    read = [await anext(stream), await anext(stream)]
    running = _running(root)

    await stream.aclose()

    assert read == ["a", "b"]
    assert running == ["page.html.j2", "body"]
    assert _running(root) == []


async def test_a_cancelled_rendering_closes_what_was_running(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    waiting = asyncio.Event()

    async def wait() -> str:
        waiting.set()
        _ = await asyncio.Event().wait()
        return ""

    environment = profiled({"page.html.j2": "{% block body %}{{ wait() }}{% endblock %}"})
    root = recorder.begin()
    rendering = asyncio.create_task(
        environment.get_template("page.html.j2").render_async(wait=wait)
    )
    _ = await waiting.wait()
    running = _running(root)

    _ = rendering.cancel()
    with pytest.raises(asyncio.CancelledError):
        _ = await rendering

    assert running == ["page.html.j2", "body"]
    assert _running(root) == []


async def test_requests_rendering_at_once_each_record_their_own(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    both_inside = asyncio.Barrier(2)

    async def meet() -> str:
        _ = await both_inside.wait()
        return ""

    environment = profiled(
        {
            "first.html.j2": "{% block one %}{{ meet() }}{% endblock %}",
            "second.html.j2": "{% block two %}{{ meet() }}{% endblock %}",
        }
    )

    async def request(name: str) -> list[str]:
        root = recorder.begin()
        _ = await environment.get_template(name).render_async(meet=meet)
        return outline(root)

    first, second = await asyncio.gather(request("first.html.j2"), request("second.html.j2"))

    assert first == ["template first.html.j2", "  block first.html.j2::one"]
    assert second == ["template second.html.j2", "  block second.html.j2::two"]


# -- environments it cannot profile -----------------------------------------------------------


def test_a_synchronous_environment_is_refused(recorder: ProfileRecorder) -> None:
    environment = create_environment(
        EnvironmentOptions(enable_async=False),
        jinja2.DictLoader({}),
        [ProfilerExtension(recorder)],
        {},
        template_class=ProfilingTemplate,
    )

    with pytest.raises(LogicError, match="enable_async"):
        _ = environment.from_string("x")


def test_an_environment_without_the_profiler_extension_is_refused() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [], {}, template_class=ProfilingTemplate
    )

    with pytest.raises(LogicError, match="ProfilerExtension"):
        _ = environment.from_string("x")

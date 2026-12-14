from __future__ import annotations

from typing import TYPE_CHECKING, cast

import jinja2
import pytest
from jinja2.nodes import EvalContext
from jinja2.runtime import Macro
from markupsafe import Markup

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension import ExtensionInterface
from xtr_jinja.profiler import ProfilerExtension
from xtr_jinja.profiler.profiler_extension import PROFILE_MACRO, PROFILE_RECORDER

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_jinja.profiler import Profile, ProfileRecorder

pytestmark = pytest.mark.anyio

type _Profiled = Callable[[Mapping[str, str]], jinja2.Environment]
type _Outline = Callable[[Profile], list[str]]

_PAGE = "page.html.j2"

_SITE = {
    "layout.html.j2": (
        "<title>{% block title %}Base{% endblock %}</title>{{ tick(2) }}"
        "<main>{% block body %}{% endblock %}</main>"
    ),
    "partial.html.j2": "{{ tick(6) }}<aside>{{ note }}</aside>",
    "macros.html.j2": (
        "{% macro badge(text, kind='info') %}<b class=\"{{ kind }}\">{{ text }}</b>{% endmacro %}"
        "{% macro frame(title) %}<div>{{ title }}: {{ caller() }}</div>{% endmacro %}"
    ),
    _PAGE: (
        '{% extends "layout.html.j2" %}'
        "{% macro button(label) %}{{ tick(3) }}[{{ label }}]{% endmacro %}"
        "{% block title %}{{ tick(4) }}{{ super() }} | Page{% endblock %}"
        '{% block body %}{{ tick(5) }}{% include "partial.html.j2" %}'
        '{{ button("a") }}{{ button("<b>") }}{% endblock %}'
    ),
    "everything.html.j2": (
        '{% extends "layout.html.j2" %}'
        '{% import "macros.html.j2" as ui %}'
        '{% from "macros.html.j2" import badge as tag %}'
        "{% macro row(item) %}<li>{{ item }}/{{ varargs|length }}/{{ kwargs|length }}</li>"
        "{% endmacro %}"
        "{% block title %}{{ super() }} | {{ self.body()|length }}{% endblock %}"
        "{% block body %}"
        "{% for item in items %}{{ row(item, 1, 2, extra=3) }}{% endfor %}"
        '{% include "partial.html.j2" %}'
        '{{ ui.badge("<x>") }}{{ tag("y", kind="warn") }}'
        '{% call ui.frame("t") %}inner {{ row("z") }}{% endcall %}'
        "{{ row }}:{{ row.name }}:{{ row.arguments|join(',') }}:{{ row.catch_kwargs }}:"
        "{{ row.catch_varargs }}:{{ row.caller }}:"
        '{{ row("r") is escaped }}:'
        '{% autoescape false %}{{ row("r") is escaped }}{% endautoescape %}'
        "{% endblock %}"
    ),
}


def _plain(*, autoescape: bool) -> jinja2.Environment:
    """Build an environment that is not profiled."""
    return create_environment(
        EnvironmentOptions(autoescape=autoescape), jinja2.DictLoader({}), [], {}
    )


async def _macro(source: str, *, autoescape: bool = False) -> Macro:
    """Return the macro ``m`` that ``source`` defines, as the engine itself builds it."""
    module = await _plain(autoescape=autoescape).from_string(source).make_module_async()
    macro = cast("object", vars(module)["m"])
    assert isinstance(macro, Macro)
    return macro


def _no_tick(milliseconds: int) -> str:
    """Pass no time: what ``tick`` is where no clock is read."""
    del milliseconds
    return ""


# -- what it sets on the environment ----------------------------------------------------------


def test_it_is_an_extension(recorder: ProfileRecorder) -> None:
    assert isinstance(ProfilerExtension(recorder), ExtensionInterface)


def test_it_sets_the_recorder_and_the_macro_hook_on_the_environment(
    recorder: ProfileRecorder,
) -> None:
    extension = ProfilerExtension(recorder)

    environment = create_environment(EnvironmentOptions(), jinja2.DictLoader({}), [extension], {})

    assert getattr(environment, PROFILE_RECORDER) is recorder
    assert getattr(environment, PROFILE_MACRO) == extension.profile_macro


def test_it_adds_nothing_a_template_can_name(recorder: ProfileRecorder) -> None:
    extension = ProfilerExtension(recorder)

    assert (
        extension.get_filters(),
        extension.get_functions(),
        extension.get_tests(),
        extension.get_globals(),
        extension.get_tags(),
    ) == ({}, {}, {}, {}, ())


# -- a macro it records -----------------------------------------------------------------------


async def test_a_macro_it_wraps_is_recorded_when_called(recorder: ProfileRecorder) -> None:
    macro = await _macro("{% macro m(a) %}<{{ a }}>{% endmacro %}")
    profiled = ProfilerExtension(recorder).profile_macro(macro, _PAGE, "m")
    root = recorder.begin()

    rendered = await profiled("x")

    (called,) = root.children
    assert rendered == "<x>"
    assert (called.kind, called.template, called.name) == ("macro", _PAGE, "m")
    assert called.ended is not None


async def test_a_macro_it_wraps_is_called_outside_a_profiled_request(
    recorder: ProfileRecorder,
) -> None:
    macro = await _macro("{% macro m(a) %}<{{ a }}>{% endmacro %}")
    profiled = ProfilerExtension(recorder).profile_macro(macro, _PAGE, "m")

    assert await profiled("x") == "<x>"


async def test_a_macro_it_wraps_reads_as_the_macro(recorder: ProfileRecorder) -> None:
    macro = await _macro("{% macro m(a, b=2) %}{{ varargs }}{% endmacro %}")

    profiled = ProfilerExtension(recorder).profile_macro(macro, _PAGE, "m")

    assert (
        profiled.name,
        profiled.arguments,
        profiled.catch_kwargs,
        profiled.catch_varargs,
        profiled.caller,
    ) == ("m", ("a", "b"), False, True, False)


async def test_a_macro_it_wraps_prints_as_the_macro(recorder: ProfileRecorder) -> None:
    macro = await _macro("{% macro m() %}{% endmacro %}")

    profiled = ProfilerExtension(recorder).profile_macro(macro, _PAGE, "m")

    assert (repr(profiled), str(profiled)) == ("<Macro 'm'>", "<Macro 'm'>")


async def test_a_macro_it_wraps_has_no_attribute_the_macro_lacks(
    recorder: ProfileRecorder,
) -> None:
    profiled = ProfilerExtension(recorder).profile_macro(
        await _macro("{% macro m() %}{% endmacro %}"), _PAGE, "m"
    )

    with pytest.raises(AttributeError):
        _ = profiled.missing


@pytest.mark.parametrize("autoescape", [True, False])
async def test_a_macro_it_wraps_escapes_as_where_it_is_called_from(
    recorder: ProfileRecorder, autoescape: bool
) -> None:
    macro = await _macro("{% macro m() %}<b>{% endmacro %}", autoescape=not autoescape)
    profiled = ProfilerExtension(recorder).profile_macro(macro, _PAGE, "m")
    called_from = EvalContext(_plain(autoescape=autoescape))

    rendered = await profiled(called_from)

    assert (rendered, isinstance(rendered, Markup)) == ("<b>", autoescape)


async def test_a_macro_it_wraps_refuses_what_the_macro_refuses(
    recorder: ProfileRecorder,
) -> None:
    macro = await _macro("{% macro m(a) %}{{ a }}{% endmacro %}")
    profiled = ProfilerExtension(recorder).profile_macro(macro, _PAGE, "m")
    root = recorder.begin()

    with pytest.raises(TypeError, match="takes no keyword argument 'b'"):
        _ = await profiled(b=1)

    (called,) = root.children
    assert called.ended is not None


# -- an environment built with it -------------------------------------------------------------


async def test_a_page_is_recorded_as_the_tree_of_what_it_rendered(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(_SITE)
    root = recorder.begin()

    rendered = await environment.get_template(_PAGE).render_async(note="n")

    assert rendered == ("<title>Base | Page</title><main><aside>n</aside>[a][&lt;b&gt;]</main>")
    assert outline(root) == [
        "template page.html.j2",
        "  template layout.html.j2",
        "    block page.html.j2::title",
        "      block layout.html.j2::title",
        "    block page.html.j2::body",
        "      template partial.html.j2",
        "      macro page.html.j2::button",
        "      macro page.html.j2::button",
    ]


async def test_a_page_counts_what_it_rendered(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled(_SITE)
    root = recorder.begin()

    _ = await environment.get_template(_PAGE).render_async(note="n")

    assert (root.template_count, root.block_count, root.macro_count) == (3, 3, 2)
    assert root.templates() == {_PAGE: 1, "layout.html.j2": 1, "partial.html.j2": 1}


async def test_a_page_is_timed_with_what_it_rendered_and_without(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled(_SITE)
    root = recorder.begin()

    _ = await environment.get_template(_PAGE).render_async(note="n")

    (page,) = root.children
    (layout,) = page.children
    title, body = layout.children
    partial, first, second = body.children
    assert root.duration == pytest.approx(23)
    assert [each.duration for each in (page, layout, title, body)] == pytest.approx([23, 23, 4, 17])
    assert [each.self_duration for each in (page, layout, title, body)] == pytest.approx(
        [0, 2, 4, 5]
    )
    assert [each.duration for each in (partial, first, second)] == pytest.approx([6, 3, 3])


async def test_profiling_changes_nothing_of_what_templates_render(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    variables = {"note": "<n>", "items": ["a", "<b>"]}
    plain = create_environment(
        EnvironmentOptions(), jinja2.DictLoader(_SITE), [], {"tick": _no_tick}
    )
    expected = await plain.get_template("everything.html.j2").render_async(variables)
    root = recorder.begin()

    rendered = await profiled(_SITE).get_template("everything.html.j2").render_async(variables)

    assert rendered == expected
    assert "row:item:True:True:False:True:False" in rendered
    assert (root.template_count, root.block_count, root.macro_count) == (5, 4, 16)

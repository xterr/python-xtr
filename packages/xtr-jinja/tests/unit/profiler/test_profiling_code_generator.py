from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest

from xtr_jinja.cache import SaltedFileSystemBytecodeCache
from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.profiler import ProfilerExtension, ProfilingCodeGenerator, ProfilingTemplate

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

    from xtr_jinja.profiler import Profile, ProfileRecorder

pytestmark = pytest.mark.anyio

type _Profiled = Callable[[Mapping[str, str]], jinja2.Environment]
type _Outline = Callable[[Profile], list[str]]

_MACROS = "{% macro button(label) %}[{{ label }}]{% endmacro %}"


# -- what is recorded -------------------------------------------------------------------------


async def test_a_macro_is_recorded_each_time_it_is_called(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled({"page.html.j2": _MACROS + '{{ button("a") }}{{ button("b") }}'})
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "[a][b]"
    assert outline(root) == [
        "template page.html.j2",
        "  macro page.html.j2::button",
        "  macro page.html.j2::button",
    ]


async def test_a_macro_never_called_is_not_recorded(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled({"page.html.j2": _MACROS + "plain"})
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "plain"
    assert outline(root) == ["template page.html.j2"]


async def test_a_macro_of_an_imported_template_is_recorded_under_that_template(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "macros.html.j2": _MACROS,
            "page.html.j2": '{% import "macros.html.j2" as ui %}{{ ui.button("a") }}',
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "[a]"
    assert outline(root) == [
        "template page.html.j2",
        "  template macros.html.j2",
        "  macro macros.html.j2::button",
    ]


async def test_a_macro_imported_by_name_is_recorded_under_the_name_it_was_defined_with(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "macros.html.j2": _MACROS,
            "page.html.j2": '{% from "macros.html.j2" import button as press %}{{ press("a") }}',
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "[a]"
    assert outline(root) == [
        "template page.html.j2",
        "  template macros.html.j2",
        "  macro macros.html.j2::button",
    ]


async def test_a_macro_called_with_a_body_records_what_the_body_renders_under_it(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                _MACROS + "{% macro panel(title) %}<{{ title }}:{{ caller() }}>{% endmacro %}"
                '{% call panel("t") %}{{ button("a") }}{% endcall %}'
            )
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "<t:[a]>"
    assert outline(root) == [
        "template page.html.j2",
        "  macro page.html.j2::panel",
        "    macro page.html.j2::button",
    ]


async def test_a_macro_handing_its_caller_arguments_is_recorded(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                "{% macro each(items) %}{% for item in items %}{{ caller(item) }}{% endfor %}"
                "{% endmacro %}"
                "{% call(item) each([1, 2]) %}<{{ item }}>{% endcall %}"
            )
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "<1><2>"
    assert outline(root) == ["template page.html.j2", "  macro page.html.j2::each"]


async def test_a_macro_defined_inside_a_block_is_recorded_under_the_block(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                "{% block body %}{% macro mark(text) %}*{{ text }}*{% endmacro %}"
                '{% for word in ["a", "b"] %}{{ mark(word) }}{% endfor %}{% endblock %}'
            )
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "*a**b*"
    assert outline(root) == [
        "template page.html.j2",
        "  block page.html.j2::body",
        "    macro page.html.j2::mark",
        "    macro page.html.j2::mark",
    ]


async def test_a_macro_of_an_extending_template_is_recorded_where_a_block_calls_it(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "layout.html.j2": "{% block body %}{% endblock %}",
            "page.html.j2": (
                '{% extends "layout.html.j2" %}'
                + _MACROS
                + '{% block body %}{{ button("a") }}{% endblock %}'
            ),
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "[a]"
    assert outline(root) == [
        "template page.html.j2",
        "  template layout.html.j2",
        "    block page.html.j2::body",
        "      macro page.html.j2::button",
    ]


async def test_a_macro_calling_itself_nests_each_call_under_the_last(
    recorder: ProfileRecorder, profiled: _Profiled, outline: _Outline
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                "{% macro countdown(n) %}{{ n }}{% if n %}{{ countdown(n - 1) }}{% endif %}"
                "{% endmacro %}{{ countdown(1) }}"
            )
        }
    )
    root = recorder.begin()

    rendered = await environment.get_template("page.html.j2").render_async()

    assert rendered == "10"
    assert outline(root) == [
        "template page.html.j2",
        "  macro page.html.j2::countdown",
        "    macro page.html.j2::countdown",
    ]


async def test_an_error_raised_by_a_macro_closes_what_was_running(
    recorder: ProfileRecorder, profiled: _Profiled
) -> None:
    environment = profiled(
        {
            "page.html.j2": (
                "{% macro broken() %}{{ tick(4) }}{{ 1 // zero }}{% endmacro %}{{ broken() }}"
            )
        }
    )
    root = recorder.begin()

    with pytest.raises(ZeroDivisionError):
        _ = await environment.get_template("page.html.j2").render_async(zero=0)

    (page,) = root.children
    (broken,) = page.children
    assert (page.duration, broken.duration) == pytest.approx((4, 4))


# -- the code templates compile to ------------------------------------------------------------


def test_compiled_code_wraps_each_macro_as_it_is_defined(profiled: _Profiled) -> None:
    source = profiled({}).compile(_MACROS, name="page.html.j2", raw=True)

    assert (
        "context.vars['button'] = l_0_button = "
        "environment.xtr_profile_macro(l_0_button, 'page.html.j2', 'button')"
    ) in source


def test_compiled_code_wraps_a_macro_no_other_template_sees_where_it_is_defined(
    profiled: _Profiled,
) -> None:
    source = profiled({}).compile(
        "{% block body %}" + _MACROS + "{% endblock %}", name="page.html.j2", raw=True
    )

    assert (
        "    l_0_button = environment.xtr_profile_macro(l_0_button, 'page.html.j2', 'button')"
    ) in source.splitlines()


def test_a_template_without_a_name_compiles_its_macros_as_unnamed(profiled: _Profiled) -> None:
    source = profiled({}).compile(_MACROS, raw=True)

    assert "environment.xtr_profile_macro(l_0_button, '<template>', 'button')" in source


def test_an_environment_that_is_not_profiled_compiles_no_hook() -> None:
    environment = create_environment(EnvironmentOptions(), jinja2.DictLoader({}), [], {})

    source = environment.compile(
        "{% block body %}" + _MACROS + '{{ button("a") }}{% endblock %}', raw=True
    )

    assert "xtr_profile" not in source


def test_profiled_templates_never_share_compiled_code_with_those_that_are_not(
    recorder: ProfileRecorder, tmp_path: Path
) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path))
    loader = jinja2.DictLoader({})
    plain = create_environment(options, loader, [], {})
    profiling = create_environment(
        options,
        loader,
        [ProfilerExtension(recorder)],
        {},
        code_generator_class=ProfilingCodeGenerator,
        template_class=ProfilingTemplate,
    )

    assert _cache_key(profiling) != _cache_key(plain)


def _cache_key(environment: jinja2.Environment) -> str:
    cache = environment.bytecode_cache
    assert isinstance(cache, SaltedFileSystemBytecodeCache)
    return cache.get_cache_key("page.html.j2")

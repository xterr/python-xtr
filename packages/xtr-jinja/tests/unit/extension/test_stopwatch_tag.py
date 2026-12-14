from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest
from xtr_stopwatch import Stopwatch, UnknownEventError

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension.stopwatch_extension import StopwatchExtension
from xtr_jinja.extension.stopwatch_tag import TEMPLATE_CATEGORY

if TYPE_CHECKING:
    from collections.abc import Mapping

pytestmark = pytest.mark.anyio


def _environment(stopwatch: Stopwatch | None, *, enable_async: bool = True) -> jinja2.Environment:
    return create_environment(
        EnvironmentOptions(enable_async=enable_async),
        jinja2.DictLoader({}),
        [StopwatchExtension(stopwatch)],
        {},
    )


async def _render(
    stopwatch: Stopwatch | None, source: str, context: Mapping[str, object] | None = None
) -> str:
    return await _environment(stopwatch).from_string(source).render_async(context or {})


def _timing() -> Stopwatch:
    """A stopwatch with a section open, as a unit of work timing itself has."""
    stopwatch = Stopwatch()
    stopwatch.open_section()
    return stopwatch


async def test_what_it_encloses_is_rendered_and_timed_as_a_template_event() -> None:
    stopwatch = _timing()

    rendered = await _render(stopwatch, "[{% stopwatch 'list' %}items{% endstopwatch %}]")

    event = stopwatch.get_event("list")
    assert rendered == "[items]"
    assert (event.category, event.is_started()) == (TEMPLATE_CATEGORY, False)


async def test_the_name_may_be_any_expression() -> None:
    stopwatch = _timing()

    _ = await _render(
        stopwatch, "{% stopwatch section ~ '.list' %}{% endstopwatch %}", {"section": "shop"}
    )

    assert stopwatch.get_event("shop.list").category == TEMPLATE_CATEGORY


async def test_nested_tags_each_time_their_own_event() -> None:
    stopwatch = _timing()

    rendered = await _render(
        stopwatch,
        "{% stopwatch 'outer' %}a{% stopwatch 'inner' %}b{% endstopwatch %}c{% endstopwatch %}",
    )

    assert rendered == "abc"
    assert [stopwatch.get_event(name).is_started() for name in ("outer", "inner")] == [False, False]


async def test_an_error_inside_stops_the_event_and_is_raised() -> None:
    stopwatch = _timing()

    with pytest.raises(ZeroDivisionError):
        _ = await _render(stopwatch, "{% stopwatch 'broken' %}{{ 1 // 0 }}{% endstopwatch %}")

    assert not stopwatch.get_event("broken").is_started()


async def test_without_a_section_open_nothing_is_timed() -> None:
    stopwatch = Stopwatch()

    rendered = await _render(stopwatch, "{% stopwatch 'list' %}items{% endstopwatch %}")

    assert rendered == "items"
    with pytest.raises(UnknownEventError):
        _ = stopwatch.get_event("list")


async def test_without_a_stopwatch_what_it_encloses_is_rendered_alone() -> None:
    rendered = await _render(None, "{% stopwatch 'list' %}items{% endstopwatch %}")

    assert rendered == "items"


def test_a_synchronous_environment_times_too() -> None:
    stopwatch = _timing()
    template = _environment(stopwatch, enable_async=False).from_string(
        "{% stopwatch 'list' %}items{% endstopwatch %}"
    )

    rendered = template.render()

    assert rendered == "items"
    assert stopwatch.get_event("list").category == TEMPLATE_CATEGORY


def test_a_tag_without_a_name_is_refused() -> None:
    with pytest.raises(jinja2.TemplateSyntaxError):
        _ = _environment(Stopwatch()).from_string("{% stopwatch %}items{% endstopwatch %}")


async def test_a_template_compiled_with_a_stopwatch_renders_untimed_where_there_is_none() -> None:
    compiled_with = _environment(_timing())
    code = compiled_with.compile("[{% stopwatch 'list' %}items{% endstopwatch %}]")
    without = _environment(None)

    rendered = await without.template_class.from_code(without, code, {}).render_async()

    assert rendered == "[items]"

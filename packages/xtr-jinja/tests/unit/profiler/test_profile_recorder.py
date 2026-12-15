from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from xtr_stopwatch import ROOT, SECTION_EVENT, Stopwatch

from xtr_jinja.profiler import ProfileRecorder

if TYPE_CHECKING:
    from xtr_clock import MockClock

pytestmark = pytest.mark.anyio

_PAGE = "page.html.j2"


def _milliseconds(clock: MockClock) -> float:
    return clock.now().timestamp() * 1000


# -- the request being recorded ---------------------------------------------------------------


def test_no_request_is_recorded_until_one_begins(recorder: ProfileRecorder) -> None:
    assert recorder.root() is None


def test_beginning_a_request_starts_its_root(recorder: ProfileRecorder, clock: MockClock) -> None:
    root = recorder.begin()

    assert (root.kind, root.template, root.name) == ("root", "main", "main")
    assert (root.started, root.ended, root.children) == (_milliseconds(clock), None, ())
    assert recorder.root() is root


def test_beginning_again_starts_from_nothing(recorder: ProfileRecorder) -> None:
    _ = recorder.begin()
    _ = recorder.enter("template", _PAGE, _PAGE)

    root = recorder.begin()

    assert root.children == ()
    assert recorder.root() is root


async def test_requests_handled_at_once_each_record_their_own(recorder: ProfileRecorder) -> None:
    both_inside = asyncio.Barrier(2)

    async def request(template: str) -> tuple[str, ...]:
        root = recorder.begin()
        rendering = recorder.enter("template", template, template)
        _ = await both_inside.wait()
        recorder.leave(rendering)
        return tuple(each.name for each in root.children)

    recorded = await asyncio.gather(request("first.html.j2"), request("second.html.j2"))

    assert recorded == [("first.html.j2",), ("second.html.j2",)]


async def test_a_task_the_request_starts_records_into_the_request(
    recorder: ProfileRecorder,
) -> None:
    root = recorder.begin()

    async def render() -> None:
        recorder.leave(recorder.enter("template", _PAGE, _PAGE))

    await asyncio.create_task(render())

    assert [each.name for each in root.children] == [_PAGE]


# -- where a rendering is recorded ------------------------------------------------------------


def test_a_rendering_is_recorded_under_the_root(recorder: ProfileRecorder) -> None:
    root = recorder.begin()

    page = recorder.enter("template", _PAGE, _PAGE)

    assert page is not None
    assert (page.kind, page.template, page.name) == ("template", _PAGE, _PAGE)
    assert root.children == (page,)


def test_a_rendering_started_while_another_runs_is_recorded_under_it(
    recorder: ProfileRecorder,
) -> None:
    root = recorder.begin()
    page = recorder.enter("template", _PAGE, _PAGE)
    body = recorder.enter("block", _PAGE, "body")

    button = recorder.enter("macro", _PAGE, "button")

    assert page is not None
    assert body is not None
    assert (root.children, page.children, body.children) == ((page,), (body,), (button,))


def test_a_rendering_started_after_another_ended_is_recorded_beside_it(
    recorder: ProfileRecorder,
) -> None:
    _ = recorder.begin()
    page = recorder.enter("template", _PAGE, _PAGE)
    title = recorder.enter("block", _PAGE, "title")
    recorder.leave(title)

    body = recorder.enter("block", _PAGE, "body")

    assert page is not None
    assert page.children == (title, body)


def test_nothing_is_recorded_outside_a_profiled_request(recorder: ProfileRecorder) -> None:
    assert recorder.enter("template", _PAGE, _PAGE) is None


def test_leaving_what_was_never_recorded_does_nothing(recorder: ProfileRecorder) -> None:
    recorder.leave(None)

    assert recorder.root() is None


# -- how long a rendering took ----------------------------------------------------------------


def test_a_rendering_is_timed_from_entering_it_to_leaving_it(
    recorder: ProfileRecorder, clock: MockClock
) -> None:
    _ = recorder.begin()
    clock.sleep(0.002)
    entered = _milliseconds(clock)
    page = recorder.enter("template", _PAGE, _PAGE)
    clock.sleep(0.007)

    recorder.leave(page)

    assert page is not None
    assert (page.started, page.ended) == (entered, _milliseconds(clock))
    assert page.duration == pytest.approx(7.0)


def test_a_rendering_runs_until_it_is_left(recorder: ProfileRecorder) -> None:
    _ = recorder.begin()

    page = recorder.enter("template", _PAGE, _PAGE)

    assert page is not None
    assert page.ended is None


def test_it_reads_a_clock_of_its_own_by_default() -> None:
    recorder = ProfileRecorder()
    _ = recorder.begin()

    page = recorder.enter("template", _PAGE, _PAGE)
    recorder.leave(page)

    assert page is not None
    assert page.ended is not None
    assert page.ended >= page.started


# -- the stopwatch ----------------------------------------------------------------------------


def test_a_template_is_timed_on_the_stopwatch(clock: MockClock) -> None:
    stopwatch = Stopwatch(clock)
    stopwatch.open_section()
    recorder = ProfileRecorder(clock, stopwatch)
    _ = recorder.begin()

    page = recorder.enter("template", _PAGE, _PAGE)
    clock.sleep(0.004)
    recorder.leave(page)

    stopwatch.stop_section("request")
    event = stopwatch.get_section_events("request")[_PAGE]
    assert (event.category, event.is_started()) == ("template", False)
    assert event.get_duration() == pytest.approx(4.0)


def test_a_template_rendered_inside_itself_is_timed_each_time(clock: MockClock) -> None:
    stopwatch = Stopwatch(clock)
    stopwatch.open_section()
    recorder = ProfileRecorder(clock, stopwatch)
    _ = recorder.begin()

    outer = recorder.enter("template", _PAGE, _PAGE)
    inner = recorder.enter("template", _PAGE, _PAGE)
    clock.sleep(0.003)
    recorder.leave(inner)
    recorder.leave(outer)

    stopwatch.stop_section("request")
    event = stopwatch.get_section_events("request")[_PAGE]
    assert [period.duration for period in event.get_periods()] == pytest.approx([3.0, 3.0])


def test_blocks_and_macros_are_not_timed_on_the_stopwatch(clock: MockClock) -> None:
    stopwatch = Stopwatch(clock)
    stopwatch.open_section()
    recorder = ProfileRecorder(clock, stopwatch)
    _ = recorder.begin()

    recorder.leave(recorder.enter("block", _PAGE, "body"))
    recorder.leave(recorder.enter("macro", _PAGE, "button"))

    stopwatch.stop_section("request")
    assert list(stopwatch.get_section_events("request")) == [SECTION_EVENT]


def test_nothing_is_timed_on_a_stopwatch_whose_request_opened_no_section(
    clock: MockClock,
) -> None:
    stopwatch = Stopwatch(clock)
    recorder = ProfileRecorder(clock, stopwatch)
    _ = recorder.begin()

    recorder.leave(recorder.enter("template", _PAGE, _PAGE))

    assert stopwatch.get_section_events(ROOT) == {}

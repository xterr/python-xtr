from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_jinja.profiler import Profile

if TYPE_CHECKING:
    from xtr_jinja.profiler import ProfileKind

_PAGE = "page.html.j2"


def _profile(
    kind: ProfileKind, name: str, started: float = 0.0, ended: float | None = None
) -> Profile:
    """A rendering of ``name``: the template of that name, or that block or macro of the page."""
    profile = Profile(kind, name if kind == "template" else _PAGE, name, started)
    profile.ended = ended
    return profile


def _request() -> Profile:
    """A request that rendered the page twice, the first time with a partial and a macro."""
    root = Profile("root", "main", "main", 100.0)
    page = _profile("template", _PAGE, 110.0, 150.0)
    body = _profile("block", "body", 115.0, 145.0)
    root.add_child(page)
    page.add_child(body)
    body.add_child(_profile("template", "partial.html.j2", 120.0, 130.0))
    body.add_child(_profile("macro", "button", 130.0, 135.0))
    root.add_child(_profile("template", _PAGE, 160.0, 170.0))
    return root


def test_it_keeps_what_it_times() -> None:
    profile = Profile("block", _PAGE, "body", 12.5)

    assert (profile.kind, profile.template, profile.name, profile.started) == (
        "block",
        _PAGE,
        "body",
        12.5,
    )


def test_it_starts_running_with_nothing_under_it() -> None:
    profile = Profile("template", _PAGE, _PAGE, 12.5)

    assert (profile.ended, profile.children) == (None, ())


def test_it_keeps_what_ran_under_it_in_the_order_it_ran() -> None:
    page = _profile("template", _PAGE)
    title, body = _profile("block", "title"), _profile("block", "body")

    page.add_child(title)
    page.add_child(body)

    assert page.children == (title, body)


def test_its_last_child_is_what_started_last_under_it() -> None:
    page = _profile("template", _PAGE)
    title, body = _profile("block", "title"), _profile("block", "body")
    page.add_child(title)
    page.add_child(body)

    assert page.last_child is body


def test_it_has_no_last_child_before_anything_ran_under_it() -> None:
    assert _profile("template", _PAGE).last_child is None


def test_its_duration_runs_from_its_start_to_its_end() -> None:
    assert _profile("template", _PAGE, 110.0, 150.0).duration == pytest.approx(40.0)


def test_it_has_no_duration_while_it_runs() -> None:
    assert _profile("template", _PAGE, 110.0).duration == 0.0


def test_a_request_lasts_as_long_as_what_it_rendered() -> None:
    root = _request()
    root.ended = 500.0

    assert root.duration == pytest.approx(50.0)


def test_a_request_that_rendered_nothing_has_no_duration() -> None:
    root = Profile("root", "main", "main", 100.0)
    root.ended = 500.0

    assert root.duration == 0.0


def test_its_own_duration_leaves_out_what_ran_under_it() -> None:
    page, _ = _request().children
    (body,) = page.children

    assert (page.self_duration, body.self_duration) == pytest.approx((10.0, 15.0))


def test_a_request_spends_no_time_of_its_own() -> None:
    assert _request().self_duration == 0.0


def test_its_own_duration_is_never_negative() -> None:
    page = _profile("template", _PAGE, 110.0, 120.0)
    page.add_child(_profile("block", "body", 115.0, 140.0))

    assert page.self_duration == 0.0


def test_it_counts_the_templates_blocks_and_macros_under_it_at_every_depth() -> None:
    root = _request()

    assert (root.template_count, root.block_count, root.macro_count) == (3, 1, 1)


def test_it_does_not_count_itself() -> None:
    page, _ = _request().children

    assert (page.template_count, page.block_count, page.macro_count) == (1, 1, 1)


def test_it_counts_how_often_each_template_rendered_under_it() -> None:
    assert _request().templates() == {_PAGE: 2, "partial.html.j2": 1}


def test_it_lists_templates_in_the_order_each_first_rendered() -> None:
    assert list(_request().templates()) == [_PAGE, "partial.html.j2"]


def test_it_turns_into_plain_data() -> None:
    page = _profile("template", _PAGE, 110.0, 150.0)
    page.add_child(_profile("block", "body", 115.0, 145.0))
    page.add_child(_profile("macro", "button", 146.0))

    assert page.to_data() == {
        "kind": "template",
        "template": _PAGE,
        "name": _PAGE,
        "started": 110.0,
        "ended": 150.0,
        "duration": 40.0,
        "self_duration": 10.0,
        "children": [
            {
                "kind": "block",
                "template": _PAGE,
                "name": "body",
                "started": 115.0,
                "ended": 145.0,
                "duration": 30.0,
                "self_duration": 30.0,
                "children": [],
            },
            {
                "kind": "macro",
                "template": _PAGE,
                "name": "button",
                "started": 146.0,
                "ended": None,
                "duration": 0.0,
                "self_duration": 0.0,
                "children": [],
            },
        ],
    }

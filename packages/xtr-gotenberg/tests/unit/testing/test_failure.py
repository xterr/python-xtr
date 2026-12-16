from __future__ import annotations

import pytest

from xtr_gotenberg.testing._failure import expected_lines, fail


def test_a_failure_is_an_assertion_error_saying_what_was_expected() -> None:
    with pytest.raises(AssertionError, match=r"^Failed asserting that the moon is cheese\.\n"):
        fail("the moon is cheese", ["rock"], ["cheese"])


def test_a_failure_shows_every_line_recorded_and_how_the_expected_ones_differ() -> None:
    recorded = ["a", "b", "c", "d", "e", "f", "g", "h"]

    with pytest.raises(AssertionError) as failure:
        fail("h is x", recorded, [*recorded[:-1], "x"])

    lines = str(failure.value).splitlines()
    assert lines[1:3] == ["--- recorded", "+++ expected"]
    assert lines[4:] == [" a", " b", " c", " d", " e", " f", " g", "-h", "+x"]


def test_the_expected_line_takes_the_place_of_the_first_matching_one() -> None:
    lines = [("a", False), ("b", True), ("c", False), ("d", True)]

    assert expected_lines(lines, "x") == ["a", "x", "c"]


def test_the_expected_line_comes_last_when_none_matches() -> None:
    assert expected_lines([("a", False), ("b", False)], "x") == ["a", "b", "x"]

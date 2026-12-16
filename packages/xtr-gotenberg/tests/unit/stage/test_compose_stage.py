from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import ComposeStage
from xtr_gotenberg.value_object import Placement

_TWO_UP = (Placement(page=1, x=0), Placement(source_page=2, page=1, x=420))


def test_a_named_paper_size_and_the_placements_are_sent() -> None:
    stage = ComposeStage(_TWO_UP, paper_size=PaperSize.A3)

    assert stage.to_json() == {
        "op": "compose",
        "paperSize": "A3",
        "placements": [placement.to_json() for placement in _TWO_UP],
    }


def test_both_sides_may_size_the_page_instead() -> None:
    stage = ComposeStage(_TWO_UP, paper_width="11in", paper_height="8.5in", drop_signatures=True)

    assert stage.to_json() == {
        "op": "compose",
        "paperWidth": "11in",
        "paperHeight": "8.5in",
        "placements": [placement.to_json() for placement in _TWO_UP],
        "dropSignatures": True,
    }


def test_one_side_may_override_a_named_size() -> None:
    stage = ComposeStage(_TWO_UP, paper_size=PaperSize.A4, paper_width="300mm")

    assert stage.to_json()["paperWidth"] == "300mm"


@pytest.mark.parametrize(
    ("paper_width", "paper_height"), [(None, None), ("11in", None), (None, "8.5in")]
)
def test_a_page_without_a_size_is_missing_one(
    paper_width: str | None, paper_height: str | None
) -> None:
    with pytest.raises(MissingRequiredFieldError, match="paper_size"):
        _ = ComposeStage(_TWO_UP, paper_width=paper_width, paper_height=paper_height)


@pytest.mark.parametrize("length", ["8.5xx", "0in", "-3cm"])
def test_a_side_that_is_not_a_positive_length_is_refused(length: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="length"):
        _ = ComposeStage(_TWO_UP, paper_size=PaperSize.A4, paper_height=length)


def test_a_composition_placing_nothing_is_missing_its_placements() -> None:
    with pytest.raises(MissingRequiredFieldError, match="placement"):
        _ = ComposeStage((), paper_size=PaperSize.A4)


def test_it_reads_no_file() -> None:
    assert ComposeStage(_TWO_UP, paper_size=PaperSize.A4).files() == ()

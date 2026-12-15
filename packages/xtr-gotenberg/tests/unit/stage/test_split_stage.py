from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import SplitStage


def test_splitting_in_chunks_sends_every() -> None:
    assert SplitStage(every=2).to_json() == {"op": "split", "every": 2}


def test_splitting_by_ranges_sends_them_as_a_json_array() -> None:
    stage = SplitStage(ranges=("1-3", "4"), drop_signatures=False)

    assert stage.to_json() == {"op": "split", "ranges": ["1-3", "4"], "dropSignatures": False}


@pytest.mark.parametrize("ranges", [None, ()])
def test_a_split_without_every_or_ranges_is_missing_how_to_split(
    ranges: tuple[str, ...] | None,
) -> None:
    with pytest.raises(MissingRequiredFieldError, match=r"every.*ranges"):
        _ = SplitStage(ranges=ranges)


@pytest.mark.parametrize("every", [0, -1])
def test_a_chunk_of_no_page_is_refused(every: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="every"):
        _ = SplitStage(every=every)


def test_a_blank_range_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="ranges"):
        _ = SplitStage(ranges=("1-3", " "))


def test_giving_both_is_left_for_gotenberg_to_refuse() -> None:
    assert SplitStage(every=1, ranges=("1",)).to_json() == {
        "op": "split",
        "every": 1,
        "ranges": ["1"],
    }


def test_it_reads_no_file() -> None:
    assert SplitStage(every=1).files() == ()

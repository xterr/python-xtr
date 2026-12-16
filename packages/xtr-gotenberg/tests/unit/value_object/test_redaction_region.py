from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import RedactionRegion


def test_it_is_sent_under_the_keys_gotenberg_reads() -> None:
    assert RedactionRegion(2, 10.5, 20, 100, 50.25).to_json() == {
        "page": 2,
        "x": 10.5,
        "y": 20,
        "width": 100,
        "height": 50.25,
    }


@pytest.mark.parametrize(
    ("page", "width", "height"),
    [(0, 100, 50), (1, 0, 50), (1, 100, -1)],
)
def test_it_refuses_a_page_before_the_first_or_an_empty_rectangle(
    page: int, width: float, height: float
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="redaction region"):
        _ = RedactionRegion(page, 0, 0, width, height)

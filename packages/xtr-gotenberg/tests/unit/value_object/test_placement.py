from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import Placement


def test_a_placement_left_to_its_defaults_draws_the_first_page_unscaled_at_the_corner() -> None:
    assert Placement().to_json() == {
        "sourcePage": 1,
        "page": 1,
        "x": 0,
        "y": 0,
        "scale": 1,
        "rotation": 0,
    }


def test_everything_it_is_given_is_sent_under_the_keys_gotenberg_reads() -> None:
    placement = Placement(
        source="cover.pdf", source_page=3, page=2, x=36, y=72.5, scale=0.5, rotation=90
    )

    assert placement.to_json() == {
        "source": "cover.pdf",
        "sourcePage": 3,
        "page": 2,
        "x": 36,
        "y": 72.5,
        "scale": 0.5,
        "rotation": 90,
    }


@pytest.mark.parametrize(
    ("source_page", "page", "scale"),
    [(0, 1, 1), (1, 0, 1), (1, 1, 0), (1, 1, -1)],
)
def test_it_refuses_a_page_before_the_first_or_a_scale_that_is_not_positive(
    source_page: int, page: int, scale: float
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="placement"):
        _ = Placement(source_page=source_page, page=page, scale=scale)

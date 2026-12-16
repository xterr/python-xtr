from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import RotateStage


def test_the_angle_and_the_pages_are_sent_as_native_json() -> None:
    assert RotateStage(angle=90, pages="1-2").to_json() == {
        "op": "rotate",
        "angle": 90,
        "pages": "1-2",
    }


def test_left_without_pages_it_turns_every_page() -> None:
    assert RotateStage(180).to_json() == {"op": "rotate", "angle": 180}


@pytest.mark.parametrize("angle", [0, -90, 270, 360])
def test_any_multiple_of_90_is_taken(angle: int) -> None:
    assert RotateStage(angle).angle == angle


@pytest.mark.parametrize("angle", [45, 91, -1])
def test_an_angle_that_is_not_a_multiple_of_90_is_refused(angle: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="multiple of 90"):
        _ = RotateStage(angle)


def test_it_reads_no_file() -> None:
    assert RotateStage(90).files() == ()

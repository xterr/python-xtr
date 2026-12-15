from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import RotatePdfBuilder
from xtr_gotenberg.bundle import RotatePdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_rotate_builder() -> None:
    assert RotatePdfOptionsConfig.builder_class is RotatePdfBuilder


@pytest.mark.parametrize("angle", [90, -270, 0])
def test_a_quarter_turn_is_taken(angle: int) -> None:
    assert RotatePdfOptionsConfig(angle=angle).angle == angle


def test_an_angle_that_is_no_quarter_turn_is_refused() -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=r"angle .* must be a multiple of 90"
    ):
        _ = RotatePdfOptionsConfig(angle=45)

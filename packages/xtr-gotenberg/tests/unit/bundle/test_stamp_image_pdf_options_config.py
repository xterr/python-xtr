from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import StampImagePdfBuilder
from xtr_gotenberg.bundle import StampImagePdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_stamp_image_builder() -> None:
    assert StampImagePdfOptionsConfig.builder_class is StampImagePdfBuilder


@pytest.mark.parametrize("opacity", [0, 1])
def test_an_opacity_from_0_to_1_is_taken(opacity: float) -> None:
    assert StampImagePdfOptionsConfig(opacity=opacity).opacity == opacity


def test_an_opacity_outside_0_to_1_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"opacity .* must be from 0 to 1"):
        _ = StampImagePdfOptionsConfig(opacity=-0.1)

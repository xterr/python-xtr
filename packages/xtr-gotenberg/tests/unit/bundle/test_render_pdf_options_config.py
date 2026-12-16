from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import RenderPdfBuilder
from xtr_gotenberg.bundle import RenderPdfOptionsConfig
from xtr_gotenberg.enumeration import RenderFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_render_builder() -> None:
    assert RenderPdfOptionsConfig.builder_class is RenderPdfBuilder


def test_a_resolution_of_1_or_more_is_taken() -> None:
    assert RenderPdfOptionsConfig(dpi=1).dpi == 1


def test_a_resolution_below_1_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"dpi .* must be 1 or more"):
        _ = RenderPdfOptionsConfig(dpi=0)


@pytest.mark.parametrize("quality", [1, 100])
def test_a_jpeg_quality_from_1_to_100_is_taken(quality: int) -> None:
    config = RenderPdfOptionsConfig(format=RenderFormat.JPEG, quality=quality)

    assert (config.format, config.quality) == (RenderFormat.JPEG, quality)


@pytest.mark.parametrize("quality", [0, 101])
def test_a_jpeg_quality_outside_1_to_100_is_refused(quality: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"quality .* from 1 to 100"):
        _ = RenderPdfOptionsConfig(format=RenderFormat.JPEG, quality=quality)


@pytest.mark.parametrize("image_format", [None, RenderFormat.PNG])
def test_a_quality_without_the_jpeg_format_is_refused(image_format: RenderFormat | None) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="quality needs format=jpeg"):
        _ = RenderPdfOptionsConfig(format=image_format, quality=80)


def test_a_png_without_a_quality_is_taken() -> None:
    assert RenderPdfOptionsConfig(format=RenderFormat.PNG).format is RenderFormat.PNG

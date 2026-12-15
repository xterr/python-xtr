from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import RenderFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import RenderStage


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert RenderStage().to_json() == {"op": "render"}


def test_a_jpeg_rendering_sends_its_quality() -> None:
    stage = RenderStage(pages="1", dpi=72, format=RenderFormat.JPEG, quality=80)

    assert stage.to_json() == {
        "op": "render",
        "pages": "1",
        "dpi": 72,
        "format": "jpeg",
        "quality": 80,
    }


@pytest.mark.parametrize("quality", [1, 100])
def test_a_jpeg_quality_from_1_to_100_is_taken(quality: int) -> None:
    assert RenderStage(format=RenderFormat.JPEG, quality=quality).quality == quality


@pytest.mark.parametrize("quality", [0, 101])
def test_a_jpeg_quality_outside_1_to_100_is_refused(quality: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="quality"):
        _ = RenderStage(format=RenderFormat.JPEG, quality=quality)


@pytest.mark.parametrize("image_format", [None, RenderFormat.PNG])
def test_a_quality_is_refused_for_png(image_format: RenderFormat | None) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"quality.*jpeg"):
        _ = RenderStage(format=image_format, quality=80)


def test_a_resolution_below_1_dpi_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="dpi"):
        _ = RenderStage(dpi=0)


def test_it_reads_no_file() -> None:
    assert RenderStage().files() == ()

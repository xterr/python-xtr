from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import ScreenshotFormat


@pytest.mark.parametrize("image_format", list(ScreenshotFormat))
def test_a_format_is_sent_as_the_value_gotenberg_reads(image_format: ScreenshotFormat) -> None:
    assert f"{image_format}" == image_format.value


def test_a_format_is_read_back_from_its_value() -> None:
    assert ScreenshotFormat("webp") is ScreenshotFormat.WEBP

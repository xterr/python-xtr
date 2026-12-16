from __future__ import annotations

import pytest

from xtr_gotenberg.bundle._screenshot_options_config import ScreenshotOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


@pytest.mark.parametrize("quality", [1, 100])
def test_a_quality_gotenberg_takes_is_taken(quality: int) -> None:
    assert ScreenshotOptionsConfig(quality=quality).quality == quality


@pytest.mark.parametrize("quality", [0, 101])
def test_a_quality_outside_1_to_100_is_refused(quality: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"quality .* from 1 to 100"):
        _ = ScreenshotOptionsConfig(quality=quality)


def test_a_finite_scale_factor_is_taken() -> None:
    assert ScreenshotOptionsConfig(device_scale_factor=2).device_scale_factor == 2


@pytest.mark.parametrize("factor", [float("nan"), float("inf")])
def test_a_scale_factor_that_is_no_number_is_refused(factor: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"device_scale_factor .* finite"):
        _ = ScreenshotOptionsConfig(device_scale_factor=factor)


def test_the_options_of_every_chromium_page_are_checked_too() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="wait_delay"):
        _ = ScreenshotOptionsConfig(wait_delay="soon")

from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import ImageResolutionDpi


@pytest.mark.parametrize("resolution", list(ImageResolutionDpi))
def test_a_resolution_is_sent_as_its_number(resolution: ImageResolutionDpi) -> None:
    assert f"{resolution}" == str(resolution.value)


def test_a_resolution_is_read_back_from_its_number() -> None:
    assert ImageResolutionDpi(300) is ImageResolutionDpi.DPI_300

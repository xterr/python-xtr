from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import StampImageExtension


@pytest.mark.parametrize("extension", [".png", ".jpg", ".jpeg"])
def test_an_image_gotenberg_stamps_is_one_of_them(extension: str) -> None:
    assert extension in StampImageExtension


def test_anything_else_is_not() -> None:
    assert ".gif" not in StampImageExtension

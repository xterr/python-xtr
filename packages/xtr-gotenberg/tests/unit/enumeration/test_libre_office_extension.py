from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import LibreOfficeExtension


@pytest.mark.parametrize("extension", [".docx", ".odt", ".123", ".602", ".xlsx"])
def test_an_extension_libreoffice_converts_is_one_of_them(extension: str) -> None:
    assert extension in LibreOfficeExtension


@pytest.mark.parametrize("extension", [".exe", ".epub", "docx"])
def test_anything_else_is_not(extension: str) -> None:
    assert extension not in LibreOfficeExtension


def test_an_extension_starting_with_a_digit_is_named_after_it() -> None:
    assert LibreOfficeExtension.EXT_123 == ".123"

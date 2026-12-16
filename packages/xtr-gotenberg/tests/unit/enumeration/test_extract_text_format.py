from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import ExtractTextFormat


@pytest.mark.parametrize("text_format", list(ExtractTextFormat))
def test_a_format_is_sent_as_the_value_gotenberg_reads(text_format: ExtractTextFormat) -> None:
    assert f"{text_format}" == text_format.value


def test_a_format_is_read_back_from_its_value() -> None:
    assert ExtractTextFormat("markdown") is ExtractTextFormat.MARKDOWN

from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import EmulatedMediaType


@pytest.mark.parametrize("media_type", list(EmulatedMediaType))
def test_a_media_type_is_sent_as_the_value_gotenberg_reads(
    media_type: EmulatedMediaType,
) -> None:
    assert f"{media_type}" == media_type.value


def test_a_media_type_is_read_back_from_its_value() -> None:
    assert EmulatedMediaType("print") is EmulatedMediaType.PRINT

from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import Magnification


@pytest.mark.parametrize("magnification", list(Magnification))
def test_a_magnification_is_sent_as_the_value_gotenberg_reads(
    magnification: Magnification,
) -> None:
    assert f"{magnification}" == magnification.value


def test_a_magnification_is_read_back_from_its_value() -> None:
    assert Magnification("fitVisible") is Magnification.FIT_VISIBLE

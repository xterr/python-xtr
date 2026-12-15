from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import StampPosition


@pytest.mark.parametrize("position", list(StampPosition))
def test_a_position_is_sent_as_the_value_gotenberg_reads(position: StampPosition) -> None:
    assert f"{position}" == position.value


def test_a_position_is_read_back_from_its_value() -> None:
    assert StampPosition("bottom-right") is StampPosition.BOTTOM_RIGHT

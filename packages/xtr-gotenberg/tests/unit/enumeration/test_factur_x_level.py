from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import FacturXLevel


@pytest.mark.parametrize("level", list(FacturXLevel))
def test_a_level_is_sent_as_the_value_gotenberg_reads(level: FacturXLevel) -> None:
    assert f"{level}" == level.value


@pytest.mark.parametrize(
    ("value", "level"),
    [("BASIC WL", FacturXLevel.BASIC_WL), ("EN 16931", FacturXLevel.EN_16931)],
)
def test_a_level_with_a_space_is_read_back_from_its_value(value: str, level: FacturXLevel) -> None:
    assert FacturXLevel(value) is level

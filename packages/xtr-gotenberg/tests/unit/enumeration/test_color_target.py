from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import ColorTarget


@pytest.mark.parametrize("target", list(ColorTarget))
def test_a_target_is_sent_as_the_value_gotenberg_reads(target: ColorTarget) -> None:
    assert f"{target}" == target.value


def test_a_target_is_read_back_from_its_value() -> None:
    assert ColorTarget("output-intent") is ColorTarget.OUTPUT_INTENT

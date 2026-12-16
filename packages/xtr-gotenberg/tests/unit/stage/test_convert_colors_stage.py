from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import ColorTarget
from xtr_gotenberg.stage import ConvertColorsStage


@pytest.mark.parametrize("target", list(ColorTarget))
def test_the_target_is_sent_as_the_value_gotenberg_reads(target: ColorTarget) -> None:
    assert ConvertColorsStage(target).to_json() == {"op": "convert-colors", "target": target.value}


def test_drop_signatures_is_sent_as_a_boolean() -> None:
    assert ConvertColorsStage(ColorTarget.GRAY, drop_signatures=True).to_json() == {
        "op": "convert-colors",
        "target": "gray",
        "dropSignatures": True,
    }


def test_it_reads_no_file() -> None:
    assert ConvertColorsStage(ColorTarget.RGB).files() == ()

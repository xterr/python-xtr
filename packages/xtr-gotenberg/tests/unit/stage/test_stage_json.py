from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_gotenberg.enumeration import StageOperation, StampPosition
from xtr_gotenberg.stage._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import JsonValue


def test_the_operation_comes_first_under_op() -> None:
    item = stage_json(StageOperation.ROTATE, {"angle": 90})

    assert list(item.items()) == [("op", "rotate"), ("angle", 90)]


def test_an_option_holding_none_is_left_out() -> None:
    assert stage_json(StageOperation.ROTATE, {"angle": 90, "pages": None}) == {
        "op": "rotate",
        "angle": 90,
    }


def test_false_zero_and_empty_values_are_kept() -> None:
    options: dict[str, JsonValue] = {"dropSignatures": False, "x": 0, "pages": "", "ranges": []}

    assert stage_json(StageOperation.SPLIT, options) == {"op": "split", **options}


def test_an_enumeration_member_is_written_as_its_plain_value() -> None:
    item = stage_json(StageOperation.STAMP_TEXT, {"position": StampPosition.TOP_LEFT})

    assert type(item["position"]) is str
    assert type(item["op"]) is str
    assert item["position"] == "top-left"

from __future__ import annotations

import pytest

from xtr_gotenberg.builder._control_characters import control_characters


def test_each_control_character_is_found_once_in_the_order_held() -> None:
    assert control_characters("a\r\nb\r\x00\x1f\x7f") == ["\r", "\n", "\x00", "\x1f", "\x7f"]


@pytest.mark.parametrize("text", ["", "order-42", "a b ~", "Zoë", "\u00a0\u2028"])
def test_printable_text_and_anything_outside_ascii_hold_none(text: str) -> None:
    assert control_characters(text) == []

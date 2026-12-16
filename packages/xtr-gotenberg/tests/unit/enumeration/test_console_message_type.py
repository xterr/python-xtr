from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import ConsoleMessageType


@pytest.mark.parametrize("message_type", list(ConsoleMessageType))
def test_a_message_type_is_sent_as_the_value_gotenberg_reads(
    message_type: ConsoleMessageType,
) -> None:
    assert f"{message_type}" == message_type.value


def test_a_message_type_is_read_back_from_its_value() -> None:
    assert ConsoleMessageType("assert") is ConsoleMessageType.ASSERT

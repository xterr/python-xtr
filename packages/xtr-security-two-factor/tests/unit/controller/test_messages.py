"""The generic messages the step's routes tell a client speaking JSON."""

from __future__ import annotations

from xtr_security_two_factor.controller import _messages


def _messages_told() -> list[str]:
    return [getattr(_messages, name) for name in _messages.__all__]


def test_each_message_is_a_sentence_of_its_own() -> None:
    told = _messages_told()

    assert len(set(told)) == len(told)
    assert all(message[0].isupper() and message.endswith(".") for message in told)


def test_no_message_names_an_account_or_an_address() -> None:
    assert not any("@" in message or "%" in message for message in _messages_told())

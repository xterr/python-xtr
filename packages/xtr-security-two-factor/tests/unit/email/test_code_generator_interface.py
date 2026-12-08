"""What sends a user a fresh code by email."""

from __future__ import annotations

from tests.support.emails import sending
from xtr_security_two_factor.email.code_generator_interface import CodeGeneratorInterface


def test_the_shipped_sender_answers_to_it() -> None:
    assert isinstance(sending().generator(), CodeGeneratorInterface)


def test_an_object_sending_nothing_does_not() -> None:
    assert not isinstance(object(), CodeGeneratorInterface)

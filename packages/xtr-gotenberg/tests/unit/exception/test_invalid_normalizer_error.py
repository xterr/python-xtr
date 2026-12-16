from __future__ import annotations

from xtr_gotenberg.exception import InvalidNormalizerError, LogicError


def test_it_is_a_logic_error_of_this_package() -> None:
    assert issubclass(InvalidNormalizerError, LogicError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(InvalidNormalizerError("the writer of waitDelay is not callable")) == (
        "the writer of waitDelay is not callable"
    )

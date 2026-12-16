from __future__ import annotations

from xtr_gotenberg.exception import GotenbergError


def test_it_is_an_exception() -> None:
    assert issubclass(GotenbergError, Exception)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(GotenbergError("the document could not be made")) == (
        "the document could not be made"
    )

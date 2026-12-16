from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, MissingRequiredFieldError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(MissingRequiredFieldError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(MissingRequiredFieldError("a pipe needs at least one stage")) == (
        "a pipe needs at least one stage"
    )

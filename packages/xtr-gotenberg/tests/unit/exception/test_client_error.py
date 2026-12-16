from __future__ import annotations

from xtr_gotenberg.exception import ClientError, GotenbergRuntimeError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(ClientError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(ClientError("Gotenberg answered 400: unknown form field")) == (
        "Gotenberg answered 400: unknown form field"
    )

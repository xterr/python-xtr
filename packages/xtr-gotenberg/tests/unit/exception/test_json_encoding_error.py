from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, JsonEncodingError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(JsonEncodingError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(JsonEncodingError("metadata cannot be encoded as JSON")) == (
        "metadata cannot be encoded as JSON"
    )

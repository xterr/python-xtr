from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, VersionCompatibilityError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(VersionCompatibilityError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(VersionCompatibilityError("Gotenberg 8.17.0 is older than 9.0")) == (
        "Gotenberg 8.17.0 is older than 9.0"
    )

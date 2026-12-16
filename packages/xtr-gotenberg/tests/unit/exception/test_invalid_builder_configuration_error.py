from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, InvalidBuilderConfigurationError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(InvalidBuilderConfigurationError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(InvalidBuilderConfigurationError('"8.5xx" is not a length')) == (
        '"8.5xx" is not a length'
    )

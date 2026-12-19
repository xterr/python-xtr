from __future__ import annotations

from xtr_csp.exception import CspError, InvalidDirectiveError


def test_it_is_a_csp_error_and_a_value_error() -> None:
    error = InvalidDirectiveError("scritp-src", "it is not a directive")

    assert isinstance(error, CspError)
    assert isinstance(error, ValueError)


def test_it_carries_the_directive_and_the_reason() -> None:
    error = InvalidDirectiveError("scritp-src", "it is not a directive")

    assert (error.directive, error.reason) == ("scritp-src", "it is not a directive")


def test_its_message_names_the_directive_and_the_reason() -> None:
    error = InvalidDirectiveError("scritp-src", "it is not a directive")

    assert str(error) == 'invalid directive "scritp-src": it is not a directive'

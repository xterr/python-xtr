"""The invalid-payload error is an authentication error naming the absent claim."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_jwt.exception.invalid_payload_error import InvalidPayloadError


def test_it_is_an_authentication_error() -> None:
    assert issubclass(InvalidPayloadError, AuthenticationError)


def test_it_names_the_absent_claim_in_its_message_data() -> None:
    error = InvalidPayloadError("username")

    assert error.invalid_key == "username"
    assert error.get_message_key() == 'Unable to find key "%key%" in the token payload.'
    assert error.get_message_data() == {"%key%": "username"}


def test_its_internal_message_names_the_absent_claim() -> None:
    assert str(InvalidPayloadError("username")) == (
        'Unable to find key "username" in the token payload.'
    )

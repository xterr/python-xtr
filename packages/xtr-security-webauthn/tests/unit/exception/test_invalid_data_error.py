"""A value that is not what WebAuthn's data says it must be."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_a_webauthn_error() -> None:
    assert issubclass(InvalidDataError, WebauthnError)


def test_it_is_no_authentication_error_a_caller_must_turn_one_into() -> None:
    assert not issubclass(InvalidDataError, AuthenticationError)


def test_it_keeps_its_message() -> None:
    assert str(InvalidDataError("The challenge is too short.")) == "The challenge is too short."

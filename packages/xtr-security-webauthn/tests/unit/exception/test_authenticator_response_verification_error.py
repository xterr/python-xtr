"""A response from an authenticator that failed a check of the ceremony."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError, BadCredentialsError

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_an_authentication_error_the_firewall_answers() -> None:
    assert issubclass(AuthenticatorResponseVerificationError, AuthenticationError)


def test_it_is_a_webauthn_error() -> None:
    assert issubclass(AuthenticatorResponseVerificationError, WebauthnError)


def test_its_public_text_is_the_familys_generic_one() -> None:
    error = AuthenticatorResponseVerificationError("The origin is not allowed.")

    assert error.get_message_key() == BadCredentialsError.MESSAGE_KEY
    assert str(error) == "The origin is not allowed."

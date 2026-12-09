"""A credential id the server holds no passkey for."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError, BadCredentialsError

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.unknown_credential_error import UnknownCredentialError
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_an_authentication_error_and_a_webauthn_error() -> None:
    assert issubclass(UnknownCredentialError, AuthenticationError)
    assert issubclass(UnknownCredentialError, WebauthnError)


def test_it_is_no_failed_verification_of_a_response() -> None:
    assert not issubclass(UnknownCredentialError, AuthenticatorResponseVerificationError)


def test_it_carries_the_credential_id_the_client_sent() -> None:
    error = UnknownCredentialError("q83vEjRWeJA")

    assert error.credential_id == "q83vEjRWeJA"
    assert error.get_message_data() == {"%credential_id%": "q83vEjRWeJA"}


def test_its_public_text_is_the_familys_generic_one() -> None:
    error = UnknownCredentialError("q83vEjRWeJA")

    assert error.get_message_key() == BadCredentialsError.MESSAGE_KEY


def test_it_is_rebuilt_from_a_session_with_the_id_its_data_kept() -> None:
    error = UnknownCredentialError("q83vEjRWeJA")

    rebuilt = UnknownCredentialError.from_session(
        error.get_message_key(),
        error.get_message_data(),
    )

    assert rebuilt.credential_id == "q83vEjRWeJA"


def test_a_session_that_kept_no_id_rebuilds_one_naming_none() -> None:
    rebuilt = UnknownCredentialError.from_session(BadCredentialsError.MESSAGE_KEY, {})

    assert rebuilt.credential_id is None

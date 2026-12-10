"""A user handle that is not the one the credential was registered for."""

from __future__ import annotations

from xtr_security_core.exception import BadCredentialsError

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.invalid_user_handle_error import InvalidUserHandleError


def test_it_is_a_failed_verification_of_a_response() -> None:
    assert issubclass(InvalidUserHandleError, AuthenticatorResponseVerificationError)


def test_its_public_text_tells_nothing_of_the_step_that_failed() -> None:
    error = InvalidUserHandleError("internal")

    assert error.get_message_key() == BadCredentialsError.MESSAGE_KEY

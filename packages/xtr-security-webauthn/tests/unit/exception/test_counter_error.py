"""A signature counter that went backwards."""

from __future__ import annotations

from xtr_security_core.exception import BadCredentialsError

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.counter_error import CounterError


def test_it_is_a_failed_verification_of_a_response() -> None:
    assert issubclass(CounterError, AuthenticatorResponseVerificationError)


def test_its_public_text_tells_nothing_of_the_step_that_failed() -> None:
    error = CounterError("internal")

    assert error.get_message_key() == BadCredentialsError.MESSAGE_KEY

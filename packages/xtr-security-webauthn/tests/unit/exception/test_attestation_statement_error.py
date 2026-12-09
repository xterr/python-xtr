"""An attestation statement that does not verify."""

from __future__ import annotations

from xtr_security_core.exception import BadCredentialsError

from xtr_security_webauthn.exception.attestation_statement_error import AttestationStatementError
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)


def test_it_is_a_failed_verification_of_a_response() -> None:
    assert issubclass(AttestationStatementError, AuthenticatorResponseVerificationError)


def test_its_public_text_tells_nothing_of_the_step_that_failed() -> None:
    error = AttestationStatementError("internal")

    assert error.get_message_key() == BadCredentialsError.MESSAGE_KEY

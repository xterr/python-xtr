"""What checks a code from an authenticator app, and draws the secret one is enrolled with."""

from __future__ import annotations

from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_authenticator_interface import (
    TotpAuthenticatorInterface,
)


def test_the_shipped_authenticator_answers_to_it() -> None:
    assert isinstance(TotpAuthenticator(), TotpAuthenticatorInterface)


def test_an_object_that_checks_no_code_does_not() -> None:
    assert not isinstance(object(), TotpAuthenticatorInterface)

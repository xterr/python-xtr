"""What a stored authenticator-app enrolment answers to."""

from __future__ import annotations

from tests.support.models import a_totp_credential
from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface


def test_the_shipped_enrolment_answers_to_it() -> None:
    assert isinstance(a_totp_credential(), TotpCredentialInterface)


def test_an_object_holding_nothing_does_not() -> None:
    assert not isinstance(object(), TotpCredentialInterface)

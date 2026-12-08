"""What a stored email address answers to."""

from __future__ import annotations

from tests.support.models import an_email_credential
from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface


def test_the_shipped_address_answers_to_it() -> None:
    assert isinstance(an_email_credential(), EmailCredentialInterface)


def test_an_object_holding_nothing_does_not() -> None:
    assert not isinstance(object(), EmailCredentialInterface)

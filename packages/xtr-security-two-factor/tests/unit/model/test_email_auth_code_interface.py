"""What a stored emailed code answers to."""

from __future__ import annotations

from tests.support.models import an_email_auth_code
from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface


def test_the_shipped_code_answers_to_it() -> None:
    assert isinstance(an_email_auth_code(), EmailAuthCodeInterface)


def test_an_object_holding_nothing_does_not() -> None:
    assert not isinstance(object(), EmailAuthCodeInterface)

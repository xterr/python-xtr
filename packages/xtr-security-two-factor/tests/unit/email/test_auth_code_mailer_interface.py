"""What sends a code to a user's email address."""

from __future__ import annotations

from tests.support.emails import RecordingAuthCodeMailer
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface


def test_a_mailer_of_codes_answers_to_it() -> None:
    assert isinstance(RecordingAuthCodeMailer(), AuthCodeMailerInterface)


def test_an_object_mailing_nothing_does_not() -> None:
    assert not isinstance(object(), AuthCodeMailerInterface)

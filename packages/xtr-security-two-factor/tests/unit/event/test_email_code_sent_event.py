"""The event announcing that a code was sent by email."""

from __future__ import annotations

from tests.support.models import LATER
from tests.support.sign_in import a_user
from xtr_security_two_factor.event.email_code_sent_event import EmailCodeSentEvent


def test_it_carries_what_the_moment_needs_and_no_code() -> None:
    user = a_user()

    event = EmailCodeSentEvent(user, "admin", "enrollment", "ada@example.com", LATER)

    assert event.get_user() is user
    assert event.get_realm() == "admin"
    assert event.get_purpose() == "enrollment"
    assert event.get_recipient() == "ada@example.com"
    assert event.get_expires_at() == LATER
    assert not hasattr(event, "code")

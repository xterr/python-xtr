"""The stored email address every class of one starts from."""

from __future__ import annotations

from tests.support.models import EARLIER, NOW, an_email_credential


def test_it_holds_what_it_was_enrolled_with() -> None:
    credential = an_email_credential(
        "email-7",
        "admin",
        "grace",
        recipient="grace@example.com",
        created_at=EARLIER,
    )

    assert credential.get_identifier() == "email-7"
    assert credential.get_realm() == "admin"
    assert credential.get_user_identifier() == "grace"
    assert credential.get_recipient() == "grace@example.com"
    assert credential.get_created_at() == EARLIER


def test_it_starts_unconfirmed_and_never_used() -> None:
    credential = an_email_credential()

    assert credential.is_confirmed() is False
    assert credential.get_confirmed_at() is None
    assert credential.get_last_used_at() is None


def test_confirming_records_when() -> None:
    credential = an_email_credential()

    _ = credential.confirm(NOW)

    assert credential.is_confirmed() is True
    assert credential.get_confirmed_at() == NOW


def test_confirming_answers_the_address() -> None:
    credential = an_email_credential()

    assert credential.confirm(NOW) is credential


def test_a_use_records_when() -> None:
    credential = an_email_credential(confirmed_at=EARLIER)

    assert credential.use(NOW) is credential
    assert credential.get_last_used_at() == NOW


def test_its_reading_names_neither_the_address_nor_the_user() -> None:
    reading = repr(an_email_credential(user_identifier="grace", recipient="grace@example.com"))

    assert reading == "EmailCredential(realm='default', confirmed=False)"

"""The stored emailed code every class of one starts from."""

from __future__ import annotations

from datetime import timedelta

from tests.support.models import EARLIER, LATER, NOW, an_email_auth_code


def test_it_holds_what_it_was_sent_with() -> None:
    code = an_email_auth_code(
        "emailed-7",
        "admin",
        "grace",
        credential_identifier="email-7",
        purpose="enrollment",
        code_hash="hashed",
        sent_at=EARLIER,
        expires_at=LATER,
    )

    assert code.get_identifier() == "emailed-7"
    assert code.get_realm() == "admin"
    assert code.get_user_identifier() == "grace"
    assert code.get_credential_identifier() == "email-7"
    assert code.get_purpose() == "enrollment"
    assert code.get_code_hash() == "hashed"
    assert code.get_sent_at() == EARLIER
    assert code.get_expires_at() == LATER


def test_it_starts_unspent_and_untried() -> None:
    code = an_email_auth_code()

    assert code.is_used() is False
    assert code.get_used_at() is None
    assert code.get_attempts() == 0


def test_spending_records_when() -> None:
    code = an_email_auth_code()

    assert code.use(NOW) is code
    assert code.is_used() is True
    assert code.get_used_at() == NOW


def test_a_code_ending_this_very_instant_still_holds() -> None:
    code = an_email_auth_code(sent_at=EARLIER, expires_at=NOW)

    assert code.is_expired(NOW) is False
    assert code.is_expired(NOW + timedelta(microseconds=1)) is True


def test_a_wrong_try_is_counted() -> None:
    code = an_email_auth_code()

    assert code.record_failure(5, NOW) is code
    assert code.get_attempts() == 1
    assert code.is_used() is False


def test_the_last_wrong_try_allowed_spends_it() -> None:
    code = an_email_auth_code()
    for _ in range(4):
        _ = code.record_failure(5, EARLIER)

    _ = code.record_failure(5, NOW)

    assert code.get_attempts() == 5
    assert code.get_used_at() == NOW


def test_its_reading_names_neither_the_hash_nor_the_user() -> None:
    reading = repr(an_email_auth_code(user_identifier="grace", code_hash="secret-hash"))

    assert reading == "EmailAuthCode(realm='default', purpose='sign_in', used=False)"

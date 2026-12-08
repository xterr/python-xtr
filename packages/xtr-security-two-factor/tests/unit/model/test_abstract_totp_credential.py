"""The stored authenticator-app enrolment every class of one starts from."""

from __future__ import annotations

from typing import final

from tests.support.models import EARLIER, NOW, a_totp_credential
from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential


@final
class _NamedTotpCredential(AbstractTotpCredential):
    """An application's own enrolment, carrying a name for the device."""

    device_name: str = "phone"


def test_it_holds_what_it_was_started_with() -> None:
    credential = a_totp_credential("totp-7", "admin", "grace", secret="sealed", created_at=EARLIER)

    assert credential.get_identifier() == "totp-7"
    assert credential.get_realm() == "admin"
    assert credential.get_user_identifier() == "grace"
    assert credential.get_secret() == "sealed"
    assert credential.get_created_at() == EARLIER


def test_its_codes_have_the_shape_every_authenticator_app_reads_unless_told_otherwise() -> None:
    credential = a_totp_credential()

    assert credential.get_algorithm() == "sha1"
    assert credential.get_digits() == 6
    assert credential.get_period() == 30


def test_its_codes_have_the_shape_it_was_given() -> None:
    credential = _NamedTotpCredential(
        "totp-1",
        "default",
        "ada",
        secret="sealed",
        created_at=NOW,
        algorithm="sha256",
        digits=8,
        period=60,
    )

    assert (credential.get_algorithm(), credential.get_digits(), credential.get_period()) == (
        "sha256",
        8,
        60,
    )


def test_it_starts_unconfirmed() -> None:
    credential = a_totp_credential()

    assert credential.is_confirmed() is False
    assert credential.get_confirmed_at() is None


def test_confirming_records_when_the_app_was_proven() -> None:
    credential = a_totp_credential()

    _ = credential.confirm(NOW)

    assert credential.is_confirmed() is True
    assert credential.get_confirmed_at() == NOW


def test_confirming_answers_the_enrolment() -> None:
    credential = a_totp_credential()

    assert credential.confirm(NOW) is credential


def test_no_time_step_is_used_at_first() -> None:
    credential = a_totp_credential()

    assert credential.get_last_used_time_step() is None
    assert credential.get_last_used_at() is None
    assert credential.is_time_step_used(0) is False


def test_using_a_time_step_records_it_and_when() -> None:
    credential = a_totp_credential()

    _ = credential.use_time_step(100, NOW)

    assert credential.get_last_used_time_step() == 100
    assert credential.get_last_used_at() == NOW


def test_using_a_time_step_answers_the_enrolment() -> None:
    credential = a_totp_credential()

    assert credential.use_time_step(100, NOW) is credential


def test_the_step_used_and_every_older_one_are_used() -> None:
    credential = a_totp_credential().use_time_step(100, NOW)

    assert credential.is_time_step_used(100) is True
    assert credential.is_time_step_used(99) is True


def test_a_later_step_is_not_used() -> None:
    credential = a_totp_credential().use_time_step(100, NOW)

    assert credential.is_time_step_used(101) is False


def test_an_application_class_keeps_what_it_adds() -> None:
    credential = _NamedTotpCredential("totp-1", "default", "ada", secret="sealed", created_at=NOW)

    assert credential.device_name == "phone"
    assert credential.is_confirmed() is False


def test_its_reading_names_neither_the_secret_nor_the_user() -> None:
    reading = repr(a_totp_credential(user_identifier="grace", secret="sealed-secret"))

    assert reading == "TotpCredential(realm='default', confirmed=False)"

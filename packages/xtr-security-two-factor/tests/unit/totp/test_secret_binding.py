"""What an authenticator app's secret is bound to: the enrolment it was drawn for."""

from __future__ import annotations

from xtr_security_two_factor.totp._secret_binding import secret_binding


def test_an_enrolment_binds_its_secret_to_its_own_identifier() -> None:
    assert secret_binding("totp-1") == secret_binding("totp-1")


def test_two_enrolments_bind_their_secrets_apart() -> None:
    assert secret_binding("totp-1") != secret_binding("totp-2")


def test_the_binding_is_labelled_as_an_enrolments() -> None:
    assert secret_binding("totp-1") != b"totp-1"
    assert secret_binding("totp-1").endswith(b"totp-1")

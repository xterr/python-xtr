"""What beginning an authenticator-app enrolment hands back, once."""

from __future__ import annotations

from xtr_security_two_factor.totp.totp_enrollment_state import TotpEnrollmentState


def test_it_holds_the_uri_and_the_secret() -> None:
    state = TotpEnrollmentState(provisioning_uri="otpauth://totp/ada?secret=ABC", secret="ABC")

    assert (state.provisioning_uri, state.secret) == ("otpauth://totp/ada?secret=ABC", "ABC")


def test_neither_is_in_its_text_form() -> None:
    state = TotpEnrollmentState(provisioning_uri="otpauth://totp/ada?secret=ABC", secret="ABC")

    assert "ABC" not in repr(state)

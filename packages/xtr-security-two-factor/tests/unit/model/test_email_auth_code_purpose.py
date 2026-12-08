"""What an emailed code was sent for."""

from __future__ import annotations

from xtr_security_two_factor.model.email_auth_code_purpose import EmailAuthCodePurpose


def test_a_code_is_sent_for_a_sign_in_or_an_enrolment() -> None:
    assert {purpose.value for purpose in EmailAuthCodePurpose} == {"sign_in", "enrollment"}


def test_a_purpose_is_the_text_it_is_stored_as() -> None:
    assert EmailAuthCodePurpose.SIGN_IN == "sign_in"
    assert isinstance(EmailAuthCodePurpose.ENROLLMENT, str)

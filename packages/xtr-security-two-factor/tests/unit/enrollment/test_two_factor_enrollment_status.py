"""Which second factors a user holds and began, as an enrolment page shows them."""

from __future__ import annotations

from xtr_security_two_factor.enrollment import TwoFactorEnrollmentStatus


def test_a_factor_not_offered_is_null() -> None:
    assert TwoFactorEnrollmentStatus().to_document() == {
        "totp": None,
        "backup_codes": None,
        "email": None,
    }


def test_a_factor_offered_tells_what_the_user_holds_and_began() -> None:
    status = TwoFactorEnrollmentStatus(
        totp_offered=True,
        totp_confirmed=True,
        backup_codes_offered=True,
        backup_codes_remaining=7,
        email_offered=True,
        email_pending_recipient="b***@e***.com",
    )

    assert status.to_document() == {
        "totp": {"confirmed": True, "pending": False},
        "backup_codes": {"remaining": 7},
        "email": {"recipient": None, "pending": "b***@e***.com"},
    }

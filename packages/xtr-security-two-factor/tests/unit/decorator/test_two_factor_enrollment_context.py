"""What an enrolment page is rendered from."""

from __future__ import annotations

from xtr_security_two_factor.decorator.two_factor_enrollment_context import (
    TwoFactorEnrollmentContext,
)


def test_by_default_nothing_is_offered_and_nothing_happened() -> None:
    context = TwoFactorEnrollmentContext()

    assert (context.recent, context.outcome, context.error, context.backup_codes) == (
        False,
        None,
        None,
        (),
    )
    assert dict(context.paths) == {}


def test_its_reading_never_shows_a_secret() -> None:
    context = TwoFactorEnrollmentContext(backup_codes=("ABCD-EFGH",), totp_secret="JBSWY3DP")

    assert "ABCD-EFGH" not in repr(context)
    assert "JBSWY3DP" not in repr(context)

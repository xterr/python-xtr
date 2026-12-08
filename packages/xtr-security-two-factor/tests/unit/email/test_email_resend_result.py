"""What asking for a sign-in code again came to."""

from __future__ import annotations

import dataclasses

import pytest

from xtr_security_two_factor.email.email_resend_result import EmailResendResult


def test_a_code_sent_waits_for_nothing_and_did_not_fail() -> None:
    result = EmailResendResult(sent=True)

    assert (result.retry_after, result.send_failed) == (0, False)


def test_it_is_a_value_that_cannot_change() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        EmailResendResult(sent=True).sent = False  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

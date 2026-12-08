"""What a code page offers the emailed code again from."""

from __future__ import annotations

import dataclasses

import pytest

from xtr_security_two_factor.decorator.email_resend_context import EmailResendContext


def test_by_default_nothing_happened_and_nothing_is_waited_for() -> None:
    context = EmailResendContext(path="/2fa/email/resend")

    assert (context.available_in, context.resent, context.send_failed, context.recipient) == (
        0,
        False,
        False,
        None,
    )


def test_it_is_a_value_that_cannot_change() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        EmailResendContext(path=None).path = "/elsewhere"  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

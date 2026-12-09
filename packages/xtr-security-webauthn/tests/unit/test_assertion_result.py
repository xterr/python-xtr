"""What a sign-in's assertion proved, for the record and the token."""

from __future__ import annotations

import dataclasses

import pytest

from xtr_security_webauthn.assertion_result import AssertionResult


def _result() -> AssertionResult:
    return AssertionResult(
        credential_id=b"\x01",
        user_handle=b"\x02",
        sign_count=3,
        user_present=True,
        user_verified=False,
        backup_eligible=True,
        backup_state=False,
        uv_initialized=True,
    )


def test_it_holds_what_the_assertion_proved() -> None:
    result = _result()

    assert result.credential_id == b"\x01"
    assert result.user_handle == b"\x02"
    assert result.sign_count == 3
    assert result.user_present
    assert not result.user_verified
    assert result.backup_eligible
    assert not result.backup_state
    assert result.uv_initialized


def test_it_cannot_be_changed() -> None:
    result = _result()

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.user_verified = True  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

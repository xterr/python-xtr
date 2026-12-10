"""What came of a passkey's removal."""

from __future__ import annotations

import dataclasses

import pytest

from tests.support.records import a_credential_record
from xtr_security_webauthn.enrollment.passkey_removal import PasskeyRemoval


def test_a_removal_carries_the_record_and_whether_it_was_the_last() -> None:
    record = a_credential_record()

    removal = PasskeyRemoval("removed", record, last_passkey=True)

    assert (removal.outcome, removal.record, removal.last_passkey) == ("removed", record, True)


def test_a_refusal_carries_no_record() -> None:
    removal = PasskeyRemoval("not_found")

    assert removal.record is None
    assert removal.last_passkey is False


def test_it_is_fixed_once_made() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(PasskeyRemoval("not_found"), "outcome", "removed")  # noqa: B010 -- the frozen write under test, refused by type checkers when written plainly

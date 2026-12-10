"""What an authenticator says about a ceremony, as the server reads it."""

from __future__ import annotations

import dataclasses

import pytest

from xtr_security_webauthn.authenticator_data import AuthenticatorData


def _data() -> AuthenticatorData:
    return AuthenticatorData(
        rp_id_hash=bytes(32),
        user_present=True,
        user_verified=False,
        backup_eligible=False,
        backup_state=False,
        sign_count=0,
    )


def test_it_carries_no_credential_and_no_extensions_by_default() -> None:
    data = _data()

    assert data.attested_credential_data is None
    assert data.extensions is None


def test_it_cannot_be_changed() -> None:
    data = _data()

    with pytest.raises(dataclasses.FrozenInstanceError):
        data.user_verified = True  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

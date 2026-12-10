"""The credential a registration made, as its authenticator data carries it."""

from __future__ import annotations

import dataclasses
from uuid import UUID

import pytest

from xtr_security_webauthn.attested_credential_data import AttestedCredentialData


def test_it_holds_the_authenticator_model_the_id_and_the_key() -> None:
    data = AttestedCredentialData(aaguid=UUID(int=0), credential_id=b"\x01", public_key=b"\xa0")

    assert (data.aaguid, data.credential_id, data.public_key) == (UUID(int=0), b"\x01", b"\xa0")


def test_it_cannot_be_changed() -> None:
    data = AttestedCredentialData(aaguid=UUID(int=0), credential_id=b"\x01", public_key=b"\xa0")

    with pytest.raises(dataclasses.FrozenInstanceError):
        data.credential_id = b"\x02"  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

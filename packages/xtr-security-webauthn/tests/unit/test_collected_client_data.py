"""The client data a browser collected for a ceremony, as the server reads it."""

from __future__ import annotations

import dataclasses

import pytest

from xtr_security_webauthn.collected_client_data import CollectedClientData


def test_it_defaults_to_a_same_origin_ceremony() -> None:
    data = CollectedClientData(type="webauthn.get", challenge=bytes(16), origin="https://a.test")

    assert data.cross_origin is False
    assert data.top_origin is None


def test_it_cannot_be_changed() -> None:
    data = CollectedClientData(type="webauthn.get", challenge=bytes(16), origin="https://a.test")

    with pytest.raises(dataclasses.FrozenInstanceError):
        data.origin = "https://b.test"  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

"""The event announcing a change of what protects a user's account."""

from __future__ import annotations

import dataclasses

import pytest
from xtr_security_core.user.in_memory_user import InMemoryUser

from xtr_security_http.event.factor_changed_event import FactorChangedEvent


def test_it_carries_the_user_the_realm_the_kind_and_the_change() -> None:
    user = InMemoryUser("ada")

    event = FactorChangedEvent(user, "default", "passkey", "enrolled")

    assert event.get_user() is user
    assert event.get_realm() == "default"
    assert event.get_kind() == "passkey"
    assert event.get_change() == "enrolled"


def test_a_notice_goes_to_the_users_address_unless_one_is_named() -> None:
    event = FactorChangedEvent(InMemoryUser("ada"), "default", "totp", "removed")

    assert event.get_notice_recipient() is None


def test_a_factor_naming_an_address_names_where_the_notice_goes() -> None:
    event = FactorChangedEvent(
        InMemoryUser("ada"),
        "default",
        "email",
        "removed",
        notice_recipient="old@example.com",
    )

    assert event.get_notice_recipient() == "old@example.com"


def test_it_cannot_be_changed_once_announced() -> None:
    event = FactorChangedEvent(InMemoryUser("ada"), "default", "passkey", "enrolled")

    with pytest.raises(dataclasses.FrozenInstanceError):
        event.kind = "totp"  # pyright: ignore[reportAttributeAccessIssue] — the refusal is the case under test  # ty: ignore[invalid-assignment]

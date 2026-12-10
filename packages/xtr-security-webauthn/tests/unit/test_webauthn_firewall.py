"""A firewall running passkeys, as the passkey routes read it."""

from __future__ import annotations

import dataclasses

import pytest

from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall


def test_it_carries_what_the_routes_read_of_the_firewall() -> None:
    firewall = WebauthnFirewall("main", "staff", "default", "strict", options_limiter="main")

    assert (firewall.name, firewall.realm) == ("main", "staff")
    assert (firewall.request_profile, firewall.creation_profile) == ("default", "strict")
    assert firewall.options_limiter == "main"


def test_a_firewall_counting_nothing_names_no_limiter() -> None:
    assert WebauthnFirewall("main", "default", "default", "default").options_limiter is None


def test_it_is_fixed_once_made() -> None:
    firewall = WebauthnFirewall("main", "default", "default", "default")

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(firewall, "realm", "other")  # noqa: B010 -- the frozen write under test, refused by type checkers when written plainly

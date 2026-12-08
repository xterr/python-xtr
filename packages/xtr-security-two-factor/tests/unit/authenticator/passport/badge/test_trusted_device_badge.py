"""The badge asking that the browser a second step is finished on be trusted."""

from __future__ import annotations

from xtr_security_http.authenticator.passport.badge.badge_interface import BadgeInterface

from xtr_security_two_factor.authenticator.passport.badge.trusted_device_badge import (
    TrustedDeviceBadge,
)


def test_the_badge_is_a_note_never_a_condition() -> None:
    assert TrustedDeviceBadge().is_resolved()


def test_the_badge_is_a_badge() -> None:
    assert isinstance(TrustedDeviceBadge(), BadgeInterface)

"""Telling a validator a browser presents: the current one, the one it replaced, or a copy."""

from __future__ import annotations

from datetime import timedelta

from tests.support.models import NOW, a_trusted_device
from xtr_security_two_factor.trusted_device._validator_check import GRACE, matches, within_grace


def test_a_hash_among_those_computed_matches() -> None:
    assert matches("hash-2", ["hash-1", "hash-2"])


def test_a_hash_among_none_computed_matches_nothing() -> None:
    assert not matches("hash-3", ["hash-1", "hash-2"])


def test_no_stored_hash_matches_nothing() -> None:
    assert not matches(None, ["hash-1"])


def test_the_grace_is_a_minute() -> None:
    assert timedelta(seconds=60) == GRACE


def test_a_validator_changed_within_the_grace_is_within_it() -> None:
    device = a_trusted_device()
    _ = device.rotate("hash-2", NOW - GRACE)

    assert within_grace(device, NOW)


def test_a_validator_changed_before_the_grace_is_past_it() -> None:
    device = a_trusted_device()
    _ = device.rotate("hash-2", NOW - GRACE - timedelta(seconds=1))

    assert not within_grace(device, NOW)


def test_a_validator_never_changed_is_past_any_grace() -> None:
    assert not within_grace(a_trusted_device(), NOW)

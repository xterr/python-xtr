"""The stored trusted browser every class of one starts from."""

from __future__ import annotations

from datetime import timedelta

from tests.support.models import EARLIER, LATER, NOW, a_trusted_device


def test_it_holds_what_it_was_trusted_with() -> None:
    device = a_trusted_device(
        "device-7",
        "admin",
        "grace",
        firewall="back_office",
        token_hash="hash-7",
        factor_generation="generation-7",
        created_at=EARLIER,
        expires_at=LATER,
        label="Firefox on a laptop",
    )

    assert device.get_identifier() == "device-7"
    assert device.get_realm() == "admin"
    assert device.get_user_identifier() == "grace"
    assert device.get_firewall() == "back_office"
    assert device.get_token_hash() == "hash-7"
    assert device.get_factor_generation() == "generation-7"
    assert device.get_created_at() == EARLIER
    assert device.get_expires_at() == LATER
    assert device.get_label() == "Firefox on a laptop"


def test_it_shows_no_label_unless_given_one() -> None:
    assert a_trusted_device().get_label() is None


def test_it_starts_never_rotated() -> None:
    device = a_trusted_device()

    assert device.get_previous_token_hash() is None
    assert device.get_last_used_at() is None


def test_rotating_keeps_the_hash_it_replaces() -> None:
    device = a_trusted_device(token_hash="hash-1")

    _ = device.rotate("hash-2", NOW)

    assert device.get_token_hash() == "hash-2"
    assert device.get_previous_token_hash() == "hash-1"
    assert device.get_last_used_at() == NOW


def test_rotating_again_keeps_only_the_hash_just_replaced() -> None:
    device = a_trusted_device(token_hash="hash-1").rotate("hash-2", EARLIER)

    _ = device.rotate("hash-3", NOW)

    assert device.get_previous_token_hash() == "hash-2"


def test_rotating_leaves_when_the_trust_ends() -> None:
    device = a_trusted_device(expires_at=LATER)

    _ = device.rotate("hash-2", NOW)

    assert device.get_expires_at() == LATER


def test_rotating_answers_the_browser() -> None:
    device = a_trusted_device()

    assert device.rotate("hash-2", NOW) is device


def test_a_trust_ending_later_has_not_ended() -> None:
    assert a_trusted_device(expires_at=LATER).is_expired(NOW) is False


def test_a_trust_ending_this_very_instant_still_holds() -> None:
    assert a_trusted_device(expires_at=NOW).is_expired(NOW) is False


def test_a_trust_ended_a_moment_ago_has_ended() -> None:
    ended = a_trusted_device(expires_at=NOW - timedelta(seconds=1))

    assert ended.is_expired(NOW) is True


def test_its_reading_names_no_hash_and_no_user() -> None:
    reading = repr(a_trusted_device(user_identifier="grace", token_hash="secret-hash"))

    assert reading == (
        "TrustedDevice(realm='default', firewall='main', expires_at='2026-12-22T09:30:00+00:00')"
    )

"""The trusted-browser cookie a step staged, before any response existed."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from xtr_security_two_factor.trusted_device.trusted_device_cookie import TrustedDeviceCookie


def test_a_set_cookie_carries_its_value_and_attributes() -> None:
    expires = datetime.now(UTC) + timedelta(days=14)

    header = TrustedDeviceCookie("__Host-trusted", "sel.val", expires).header_value()

    assert header.startswith("__Host-trusted=sel.val; expires=")
    assert "Max-Age=" in header
    assert header.endswith("; path=/; secure; httponly; samesite=lax")


def test_a_cleared_cookie_is_dated_behind_now() -> None:
    header = TrustedDeviceCookie("__Host-trusted").header_value()

    assert header.startswith("__Host-trusted=deleted; expires=")
    assert "Max-Age=0" in header
    assert header.endswith("; path=/; secure; httponly; samesite=lax")


def test_a_cookie_for_a_domain_names_it() -> None:
    header = TrustedDeviceCookie(
        "trusted",
        "sel.val",
        path="/account",
        domain="example.test",
        secure=False,
        samesite="strict",
    ).header_value()

    assert (
        header == "trusted=sel.val; path=/account; domain=example.test; httponly; samesite=strict"
    )

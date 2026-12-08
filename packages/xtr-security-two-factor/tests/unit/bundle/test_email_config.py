"""Codes sent by email as a second factor, described as inert data."""

from __future__ import annotations

from xtr_security_two_factor.bundle.email_config import EmailConfig


def test_it_is_off_unless_switched_on() -> None:
    assert EmailConfig().enabled is False


def test_it_is_switched_on_when_told() -> None:
    assert EmailConfig(enabled=True).enabled is True

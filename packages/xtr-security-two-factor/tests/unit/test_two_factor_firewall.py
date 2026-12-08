"""A firewall running the second step, as the step's own routes read it."""

from __future__ import annotations

from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall


def test_a_firewall_counting_no_code_names_no_throttling() -> None:
    assert TwoFactorFirewall("main", "default").throttling is None


def test_two_entries_of_one_firewall_alike_are_equal() -> None:
    assert TwoFactorFirewall("main", "staff", throttling="t") == TwoFactorFirewall(
        "main",
        "staff",
        throttling="t",
    )

"""The security context a firewall keeps its token in, as the session names it."""

from __future__ import annotations

from xtr_security.bundle import FirewallConfig, FormLoginConfig

from xtr_security_two_factor.factory._security_context import security_context_of


def test_a_firewall_naming_a_context_keeps_its_token_there() -> None:
    firewall = FirewallConfig(
        authenticators=(FormLoginConfig(login_path="/login"),),
        context_key="shared",
    )

    assert security_context_of("admin", firewall) == "shared"


def test_a_firewall_naming_none_keeps_a_context_named_after_it() -> None:
    firewall = FirewallConfig(authenticators=(FormLoginConfig(login_path="/login"),))

    assert security_context_of("admin", firewall) == "admin"

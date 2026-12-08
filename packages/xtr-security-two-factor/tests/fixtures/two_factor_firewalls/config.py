"""The security configuration of the fixture: a firewall with a second step, and one without.

``main`` signs users in with a form and asks those who enrolled for a code;
``other`` signs them in with a form alone. Both keep a session.
"""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_security.bundle import (
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    PlaintextHasherConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser

from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig, TwoFactorThrottlingConfig

__all__ = ["security"]


@configure
def security() -> SecurityConfig:
    """Return the fixture's security configuration."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": "secret", "roles": ["ROLE_USER"], "enabled": True}},
            ),
        },
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        firewalls={
            "other": FirewallConfig(
                pattern=r"^/other",
                stateless=False,
                provider="users",
                authenticators=(FormLoginConfig(login_path="/other/login"),),
            ),
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path="/login"),
                    TwoFactorAuthenticatorConfig(
                        throttling=TwoFactorThrottlingConfig(secret="fixture-throttling-secret"),
                    ),
                ),
            ),
        },
    )

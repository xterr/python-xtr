"""A firewall signing users in with a passkey, beside one under ``/plain`` running none."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_security.bundle import FirewallConfig, InMemoryUserProviderConfig, SecurityConfig

from xtr_security_webauthn.bundle import (
    InMemoryPersistenceConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = ["security", "webauthn"]


@configure
def security() -> SecurityConfig:
    """Sign users in with a passkey on ``main``; secure nothing under ``/plain``."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": None, "roles": ["ROLE_USER"]}}
            )
        },
        firewalls={
            "plain": FirewallConfig(pattern=r"^/plain", security=False),
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(WebauthnAuthenticatorConfig(options_throttling=None),),
            ),
        },
    )


@configure
def webauthn() -> WebauthnConfig:
    """Keep passkeys in this process, for the test relying party."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )

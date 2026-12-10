"""A firewall signing users in with a passkey, in a realm where users may hold an app."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_security.bundle import FirewallConfig, InMemoryUserProviderConfig, SecurityConfig
from xtr_security_two_factor.bundle import InMemoryPersistenceConfig as SecondFactorsInMemory
from xtr_security_two_factor.bundle import TotpConfig, TwoFactorConfig

from xtr_security_webauthn.bundle import (
    InMemoryPersistenceConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = ["security", "two_factor", "webauthn"]


@configure
def security() -> SecurityConfig:
    """Sign users in with a passkey; no firewall runs the second step."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": None, "roles": ["ROLE_USER"]}}
            )
        },
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(WebauthnAuthenticatorConfig(options_throttling=None),),
            ),
        },
    )


@configure
def two_factor() -> TwoFactorConfig:
    """Let users hold an authenticator app, kept in this process."""
    return TwoFactorConfig(persistence=SecondFactorsInMemory(), totp=TotpConfig(enabled=True))


@configure
def webauthn() -> WebauthnConfig:
    """Keep passkeys in this process, for the test relying party."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )

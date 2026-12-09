"""A firewall signing users in with a passkey, and passkeys kept in this process."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    InMemoryUserProviderConfig,
    LogoutConfig,
    SecurityConfig,
)

from xtr_security_webauthn.bundle import (
    InMemoryPersistenceConfig,
    OptionsThrottlingConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = ["security", "webauthn"]


@configure
def security() -> SecurityConfig:
    """Sign users in with a passkey on a firewall keeping a session."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": None, "roles": ["ROLE_USER"]}}
            )
        },
        access_control=(
            AccessControlConfig(path=r"^/account/passkeys", attribute="IS_AUTHENTICATED_FULLY"),
            AccessControlConfig(path=r"^/me", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                logout=LogoutConfig(),
                authenticators=(
                    WebauthnAuthenticatorConfig(
                        options_throttling=OptionsThrottlingConfig(
                            secret="a-throttling-secret-long-enough-0123456789"
                        )
                    ),
                ),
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

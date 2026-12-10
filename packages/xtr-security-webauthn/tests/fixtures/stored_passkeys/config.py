"""A firewall signing users in with a passkey, the passkeys kept on the default connection."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, env
from xtr_orm.bundle import ConnectionConfig, OrmConfig
from xtr_security.bundle import FirewallConfig, InMemoryUserProviderConfig, SecurityConfig

from xtr_security_webauthn.bundle import (
    OrmPersistenceConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = ["BIND_KEY", "URL_VARIABLE", "orm", "security", "webauthn"]

BIND_KEY: Final = "xtr_security_webauthn_stored_app"
"""Where this application's table definitions live; its own, so no other test's join them."""

URL_VARIABLE: Final = "WEBAUTHN_ORM_URL"
"""Where the connection's URL is read from, so each test gets a file of its own."""


@configure
def security() -> SecurityConfig:
    """Sign users in with a passkey on a firewall keeping a session."""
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
def webauthn() -> WebauthnConfig:
    """Keep passkeys in the default connection's tables, for the test relying party."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=OrmPersistenceConfig(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )


@configure
def orm() -> OrmConfig:
    """One connection, its definitions under a bind key of this application's own."""
    return OrmConfig(
        connections={"default": ConnectionConfig(url=env(URL_VARIABLE), bind_key=BIND_KEY)},
    )

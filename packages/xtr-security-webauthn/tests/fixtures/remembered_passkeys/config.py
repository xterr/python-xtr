"""A firewall signing users in with a passkey beside a remember-me cookie.

In ``test`` a passkey sign-in asks for no cookie; in :data:`REMEMBERED_ENV` it
may, as any sign-in does.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    FirewallConfig,
    RememberMeConfig,
    SecurityConfig,
    ServiceUserProviderConfig,
)

from tests.fixtures.remembered_passkeys.users import StampedUsers
from xtr_security_webauthn.bundle import (
    InMemoryPersistenceConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = ["REMEMBERED_ENV", "remembering_a_passkey_sign_in", "security", "webauthn"]

REMEMBERED_ENV: Final = "remembered"
"""A passkey sign-in may ask the firewall's remember-me for a cookie."""


@configure
def security() -> SecurityConfig:
    """Sign users in with a passkey, and remember them over their security stamp."""
    return SecurityConfig(
        providers={"users": ServiceUserProviderConfig(service=StampedUsers)},
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    WebauthnAuthenticatorConfig(options_throttling=None),
                    RememberMeConfig(
                        secret="a-remember-me-secret-long-enough-0123456789",
                        signature_properties=("security_stamp",),
                    ),
                ),
            ),
        },
    )


@configure
@when(REMEMBERED_ENV)
def remembering_a_passkey_sign_in(config: SecurityConfig) -> SecurityConfig:
    """Let a passkey sign-in ask for the cookie."""
    main = config.firewalls["main"]
    passkeys = WebauthnAuthenticatorConfig(options_throttling=None, remember_me=True)
    authenticators = (passkeys, *main.authenticators[1:])
    return replace(config, firewalls={"main": replace(main, authenticators=authenticators)})


@configure
def webauthn() -> WebauthnConfig:
    """Keep passkeys in this process, for the test relying party."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )

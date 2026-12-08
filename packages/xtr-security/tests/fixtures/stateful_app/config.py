"""The security configuration the stateful fixture is built from.

A stateful ``main`` firewall on ``^/`` with an OIDC login against a stand-in
provider — no network: the discovery fetches lazily, so the wiring builds —
a logout with every listener turned on, a back-channel logout recording into
the fixture's cache pool, and the provider's own session ended on logout.

The ``asserting`` environment has the login authenticate its client at the
token endpoint with a signed assertion, which reads the time it is issued at.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security_http import ClearedCookie

from xtr_security.bundle import (
    InMemoryUserProviderConfig,
    LogoutConfig,
    OidcBackChannelLogoutConfig,
    OidcEndSessionConfig,
    OidcLoginConfig,
    SecurityConfig,
)
from xtr_security.firewall_config import FirewallConfig

__all__ = ["ASSERTING_ENV", "asserting_the_client", "security"]

#: The environment where the login authenticates its client with a signed assertion.
ASSERTING_ENV: Final = "asserting"


@configure
def security() -> SecurityConfig:
    """Return the stateful fixture's security configuration."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"alice": {"password": "hashed", "roles": ["ROLE_USER"], "enabled": True}}
            )
        },
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                session_strategy="migrate",
                logout=LogoutConfig(
                    path="/logout",
                    target_path="/",
                    clear_site_data=("cache",),
                    cookie_clearing={"rememberme": ClearedCookie(path="/")},
                    # About the logout's wiring, read outside any request; the
                    # forgery check a stateful logout asks for by default is the
                    # form login's fixture to pin.
                    enable_csrf=False,
                ),
                authenticators=(
                    OidcLoginConfig(
                        issuer="https://issuer.example",
                        client_id="shop",
                        client_secret="secret",
                        signature_verifier_algorithms=("RS256",),
                        backchannel_logout=OidcBackChannelLogoutConfig(route="/logout/backchannel"),
                        end_session=OidcEndSessionConfig(post_logout_redirect_path="/bye"),
                    ),
                ),
            )
        },
    )


@configure
@when(ASSERTING_ENV)
def asserting_the_client(config: SecurityConfig) -> SecurityConfig:
    """Have the main firewall's login authenticate its client with a signed assertion."""
    main = config.firewalls["main"]
    authenticators = tuple(
        replace(
            authenticator,
            token_endpoint_auth_method="client_secret_jwt",
            # The assertion is keyed with the secret, which the length guard
            # wants at least 32 bytes of.
            client_secret="s" * 32,
        )
        if isinstance(authenticator, OidcLoginConfig)
        else authenticator
        for authenticator in main.authenticators
    )
    return replace(
        config,
        firewalls={**config.firewalls, "main": replace(main, authenticators=authenticators)},
    )

"""The security configuration the stateful fixture is built from.

A stateful ``main`` firewall on ``^/`` with an OIDC login against a stand-in
provider — no network: the discovery fetches lazily, so the wiring builds —
a logout with every listener turned on, a back-channel logout recording into
the fixture's cache pool, and the provider's own session ended on logout.

The ``asserting`` environment has the login authenticate its client at the
token endpoint with a signed assertion, which reads the time it is issued at.
The ``minting`` environment has the login mint the application's own tokens,
which the token-generate command signs and dates.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import configure, when
from xtr_security_http import ClearedCookie

from tests.fixtures.stateful_app.keys import MINTING_KEYSET
from xtr_security.bundle import (
    InMemoryUserProviderConfig,
    LogoutConfig,
    OidcBackChannelLogoutConfig,
    OidcEndSessionConfig,
    OidcLoginConfig,
    OidcTokenGeneratorConfig,
    SecurityConfig,
)
from xtr_security.firewall_config import FirewallConfig

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = [
    "ASSERTING_ENV",
    "MINTED_AUDIENCE",
    "MINTED_ISSUER",
    "MINTING_ENV",
    "asserting_the_client",
    "minting_tokens",
    "security",
]

#: The environment where the login authenticates its client with a signed assertion.
ASSERTING_ENV: Final = "asserting"

#: The environment where the login mints the application's own tokens.
MINTING_ENV: Final = "minting"

#: The issuer a minted token names.
MINTED_ISSUER: Final = "https://shop.example"

#: The audience a minted token is minted for.
MINTED_AUDIENCE: Final = "shop-api"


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
    return _with_the_login(
        config,
        lambda login: replace(
            login,
            token_endpoint_auth_method="client_secret_jwt",
            # The assertion is keyed with the secret, which the length guard
            # wants at least 32 bytes of.
            client_secret="s" * 32,
        ),
    )


@configure
@when(MINTING_ENV)
def minting_tokens(config: SecurityConfig) -> SecurityConfig:
    """Have the main firewall's login mint the application's own tokens."""
    return _with_the_login(
        config,
        lambda login: replace(
            login,
            token_generator=OidcTokenGeneratorConfig(
                algorithms=("RS256",),
                keyset=MINTING_KEYSET,
                audience=MINTED_AUDIENCE,
                issuers=(MINTED_ISSUER,),
            ),
        ),
    )


def _with_the_login(
    config: SecurityConfig,
    change: Callable[[OidcLoginConfig], OidcLoginConfig],
) -> SecurityConfig:
    """Return ``config`` with the main firewall's OIDC login changed by ``change``."""
    main = config.firewalls["main"]
    authenticators = tuple(
        change(authenticator) if isinstance(authenticator, OidcLoginConfig) else authenticator
        for authenticator in main.authenticators
    )
    return replace(
        config,
        firewalls={**config.firewalls, "main": replace(main, authenticators=authenticators)},
    )

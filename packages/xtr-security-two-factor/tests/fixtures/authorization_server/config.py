"""The deployment, and the one setting each of its environments changes.

The default environment asks a finished sign-in of the authorization endpoint,
``IS_AUTHENTICATED_FULLY``. ``SIGNED_IN_ONLY_ENV`` asks only for someone
signed in, ``IS_AUTHENTICATED`` — the rule an authorization server alone is
usually given — which a pending sign-in satisfies, and which the second step
holds it back from all the same. ``PROMPT_ENV`` is the deployment with the
OpenID Connect provider listed, its prompt step in the login firewall's chain.
``TRUSTED_PROMPT_ENV`` is that deployment letting its users trust a browser.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    PlaintextHasherConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser
from xtr_security_jwt.services.key_loader import generate_signing_key
from xtr_security_oauth2_server.bundle import (
    AuthorizationServerConfig,
    InMemoryPersistenceConfig,
    OAuth2ServerConfig,
    ScopesConfig,
)

from tests.fixtures.two_factor_firewalls.config import PASSWORD
from xtr_security_two_factor.bundle import (
    InMemoryPersistenceConfig as TwoFactorInMemoryPersistenceConfig,
)
from xtr_security_two_factor.bundle import (
    TrustedDeviceConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorConfig,
)

__all__ = [
    "ISSUER",
    "PROMPT_ENV",
    "PROMPT_LISTENER",
    "SIGNED_IN_ONLY_ENV",
    "TRUSTED_PROMPT_ENV",
    "asking_only_for_someone_signed_in",
    "deciding_the_prompt_at_the_login_firewall",
    "oauth2_server",
    "security",
    "trusting_browsers",
]

#: Who this server says it is.
ISSUER: Final = "https://testserver"

#: The algorithm the server signs with: a key pair, as an OpenID Connect
#: provider requires.
_ALGORITHM: Final = "ES256"

#: Base64url of the 32 bytes ``00 01 … 1f``: what a code is sealed with.
_ENCRYPTION_KEY: Final = "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="

#: The provider's prompt step, as a firewall's ``listeners`` names it.
PROMPT_LISTENER: Final = "openid_connect_server#prompt_listener"

#: The authorization endpoint asks only for someone signed in.
SIGNED_IN_ONLY_ENV: Final = "signed_in_only"

#: The OpenID Connect provider decides ``prompt`` at the login firewall.
PROMPT_ENV: Final = "prompt"

#: The OpenID Connect provider decides ``prompt``, and users may trust a browser.
TRUSTED_PROMPT_ENV: Final = "trusted_prompt"

#: The key the server signs with, minted once for the test run.
_PRIVATE_KEY: Final = generate_signing_key(_ALGORITHM).as_pem(private=True).decode("utf-8")


@configure
def oauth2_server() -> OAuth2ServerConfig:
    """Describe the server: who it is, what it signs and seals with, and one scope."""
    return OAuth2ServerConfig(
        authorization_server=AuthorizationServerConfig(
            private_key=_PRIVATE_KEY,
            encryption_key=_ENCRYPTION_KEY,
            encryption_key_type="key",
            issuer=ISSUER,
            signature_algorithm=_ALGORITHM,
            enable_device_code_grant=False,
        ),
        scopes=ScopesConfig(available=("read",), default=("read",)),
        persistence=InMemoryPersistenceConfig(),
    )


@configure
def security() -> SecurityConfig:
    """Sign end-users in with a form and a code, in front of the authorization endpoint."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": PASSWORD, "roles": ["ROLE_USER"]}},
            ),
        },
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        access_control=(
            AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/authorize", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path="/login"),
                    TwoFactorAuthenticatorConfig(throttling=None),
                ),
            ),
        },
    )


@configure
@when(SIGNED_IN_ONLY_ENV)
def asking_only_for_someone_signed_in(config: SecurityConfig) -> SecurityConfig:
    """Ask only for someone signed in at the authorization endpoint."""
    return replace(
        config,
        access_control=tuple(
            replace(rule, attribute="IS_AUTHENTICATED") if rule.path == r"^/authorize" else rule
            for rule in config.access_control
        ),
    )


@configure
@when(PROMPT_ENV, TRUSTED_PROMPT_ENV)
def deciding_the_prompt_at_the_login_firewall(config: SecurityConfig) -> SecurityConfig:
    """List the provider's prompt step in the login firewall's chain."""
    main = config.firewalls["main"]
    return replace(
        config,
        firewalls={**config.firewalls, "main": replace(main, listeners=(PROMPT_LISTENER,))},
    )


@configure
@when(TRUSTED_PROMPT_ENV)
def trusting_browsers() -> TwoFactorConfig:
    """Let users trust a browser, kept in this process."""
    return TwoFactorConfig(
        persistence=TwoFactorInMemoryPersistenceConfig(),
        trusted_device=TrustedDeviceConfig(enabled=True, secret="fixture-trusted-device-secret"),
    )

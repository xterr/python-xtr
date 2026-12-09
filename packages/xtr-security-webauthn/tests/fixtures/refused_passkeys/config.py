"""The security and passkey configuration of each environment the fixture is built in."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, env, when
from xtr_security.bundle import FirewallConfig, InMemoryUserProviderConfig, SecurityConfig

from xtr_security_webauthn.bundle import (
    CacheOptionsStorageConfig,
    InMemoryPersistenceConfig,
    OptionsThrottlingConfig,
    OrmPersistenceConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = [
    "DECOY_SECRET_VARIABLE",
    "ENV_SECRETS_ENV",
    "LISTED_TWICE_ENV",
    "NO_ORM_ENV",
    "SHARED_SECRET_ENV",
    "STATELESS_CACHED_ENV",
    "STATELESS_ENV",
    "THROTTLING_SECRET_VARIABLE",
    "UNCOUNTED_ENV",
    "UNTHROTTLED_ENV",
    "a_database_without_its_bundle",
    "decoys_under_an_env_secret",
    "passkeys_counted_under_an_env_secret",
    "passkeys_listed_twice",
    "passkeys_on_a_stateless_firewall",
    "passkeys_without_throttling",
    "security",
    "webauthn",
]

LISTED_TWICE_ENV: Final = "listed_twice"
SHARED_SECRET_ENV: Final = "shared_secret"
STATELESS_ENV: Final = "stateless"
STATELESS_CACHED_ENV: Final = "stateless_cached"
UNCOUNTED_ENV: Final = "uncounted"
UNTHROTTLED_ENV: Final = "unthrottled"
NO_ORM_ENV: Final = "no_orm"
ENV_SECRETS_ENV: Final = "env_secrets"
THROTTLING_SECRET_VARIABLE: Final = "WEBAUTHN_OPTIONS_THROTTLING_SECRET"
DECOY_SECRET_VARIABLE: Final = "WEBAUTHN_FAKE_CREDENTIALS_SECRET"

_SECRET: Final = "a-shared-secret-long-enough-for-both-0123456789"
_COUNTED: Final = OptionsThrottlingConfig(secret=_SECRET)


def _security(*authenticators: object, stateless: bool = False) -> SecurityConfig:
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(users={"ada": {"roles": ["ROLE_USER"]}}),
        },
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=stateless,
                provider="users",
                authenticators=authenticators,
            ),
        },
    )


@configure
def security() -> SecurityConfig:
    """A firewall passkeys serve."""
    return _security(WebauthnAuthenticatorConfig(options_throttling=_COUNTED))


@configure
def webauthn() -> WebauthnConfig:
    """Passkeys in this process, decoys under a secret of their own."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret="a-decoy-secret-of-its-own-long-enough-0123456",
    )


@configure
@when(LISTED_TWICE_ENV)
def passkeys_listed_twice() -> SecurityConfig:
    """List passkeys twice on one firewall."""
    return _security(
        WebauthnAuthenticatorConfig(options_throttling=_COUNTED),
        WebauthnAuthenticatorConfig(
            options_path="/again/options", check_path="/again/check", options_throttling=_COUNTED
        ),
    )


@configure
@when(SHARED_SECRET_ENV)
def decoys_under_the_throttling_secret() -> WebauthnConfig:
    """Make decoys with the secret the options are counted under."""
    return WebauthnConfig(persistence=InMemoryPersistenceConfig(), fake_credentials_secret=_SECRET)


@configure
@when(STATELESS_ENV)
def passkeys_on_a_stateless_firewall() -> SecurityConfig:
    """Keep pending options in a session a stateless firewall keeps none of."""
    return _security(WebauthnAuthenticatorConfig(options_throttling=_COUNTED), stateless=True)


@configure
@when(STATELESS_CACHED_ENV)
def passkeys_on_a_stateless_firewall_cached() -> SecurityConfig:
    """Keep pending options in a cache pool, for a stateless firewall."""
    return _security(WebauthnAuthenticatorConfig(options_throttling=_COUNTED), stateless=True)


@configure
@when(STATELESS_CACHED_ENV)
def options_in_a_cache() -> WebauthnConfig:
    """Keep pending options in the cache pool."""
    return WebauthnConfig(
        persistence=InMemoryPersistenceConfig(), options_storage=CacheOptionsStorageConfig()
    )


@configure
@when(UNTHROTTLED_ENV)
def passkeys_without_throttling() -> SecurityConfig:
    """Count nothing: no storage is needed."""
    return _security(WebauthnAuthenticatorConfig(options_throttling=None))


@configure
@when(NO_ORM_ENV)
def a_database_without_its_bundle() -> WebauthnConfig:
    """Keep passkeys in a database, the orm bundle left out."""
    return WebauthnConfig(persistence=OrmPersistenceConfig())


@configure
@when(ENV_SECRETS_ENV)
def passkeys_counted_under_an_env_secret() -> SecurityConfig:
    """Count options under a secret the environment gives."""
    return _security(
        WebauthnAuthenticatorConfig(
            options_throttling=OptionsThrottlingConfig(secret=env(THROTTLING_SECRET_VARIABLE))
        )
    )


@configure
@when(ENV_SECRETS_ENV)
def decoys_under_an_env_secret() -> WebauthnConfig:
    """Make decoys with a secret the environment gives."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret=env(DECOY_SECRET_VARIABLE),
    )

"""The settings of each environment the fixture is built in.

The default environment configures nothing; each other one is named for what
it changes.
"""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, env, when
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_translation.bundle import TranslationConfig

from tests.fixtures.bundle_settings.services import (
    LastProviderFirst,
    MarkedTokenFactory,
    OfficeNetworks,
    SkipsGrace,
)
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)

__all__ = [
    "ALLOW_LIST",
    "ALLOW_LIST_ENV",
    "ALLOW_LIST_FROM_THE_ENVIRONMENT_ENV",
    "ALLOW_LIST_VARIABLE",
    "BACKUP_CODES_ENV",
    "BACKUP_CODE_COUNT",
    "ENCRYPTED_ENV",
    "ENCRYPTION_KEY_VARIABLE",
    "ISSUER",
    "OWN_SERVICES_ENV",
    "RUN_TOGETHER_ALLOW_LIST_ENV",
    "TOTP_ENV",
    "TRANSLATED_ENV",
    "TRUSTED_DEVICE_ENV",
    "TRUSTED_DEVICE_SECRET_VARIABLE",
    "UNKEYED_TRUSTED_DEVICE_ENV",
    "translated_in_memory",
    "with_an_allow_list",
    "with_an_allow_list_from_the_environment",
    "with_an_authenticator_app",
    "with_backup_codes",
    "with_encryption_keys",
    "with_networks_run_together",
    "with_the_applications_own_services",
    "with_trusted_browsers",
    "with_trusted_browsers_and_no_secret",
]

#: The environment naming the application's own class for every setting that takes one.
OWN_SERVICES_ENV: Final = "own_services"

#: The environment naming an allow list, and the one kind of token a step follows.
ALLOW_LIST_ENV: Final = "allow_list"

#: The networks the allow list names.
ALLOW_LIST: Final = ("10.0.0.0/8",)

#: The environment naming two networks in one entry of the allow list.
RUN_TOGETHER_ALLOW_LIST_ENV: Final = "run_together_allow_list"

#: The environment reading the allow list's one entry from :data:`ALLOW_LIST_VARIABLE`.
ALLOW_LIST_FROM_THE_ENVIRONMENT_ENV: Final = "allow_list_from_the_environment"

#: The variable the allow list's entry is read from.
ALLOW_LIST_VARIABLE: Final = "TWO_FACTOR_ALLOWED_NETWORK"

#: The environment the translation bundle is listed in.
TRANSLATED_ENV: Final = "translated"

#: The environment the secrets are encrypted in, under a key read from the environment.
ENCRYPTED_ENV: Final = "encrypted"

#: The variable the encryption key is read from.
ENCRYPTION_KEY_VARIABLE: Final = "TWO_FACTOR_ENCRYPTION_KEY"

#: The environment offering codes from an authenticator app, kept in this process.
TOTP_ENV: Final = "totp"

#: The application's name, as an authenticator app shows it.
ISSUER: Final = "Fixture Shop"

#: The environment offering backup codes, kept in this process.
BACKUP_CODES_ENV: Final = "backup_codes"

#: How many backup codes a set has there.
BACKUP_CODE_COUNT: Final = 4

#: The environment letting users trust a browser, beside both stored factors.
TRUSTED_DEVICE_ENV: Final = "trusted_device"

#: The variable the trusted browsers' secret is read from.
TRUSTED_DEVICE_SECRET_VARIABLE: Final = "TWO_FACTOR_TRUSTED_DEVICE_SECRET"

#: The environment letting users trust a browser, naming no secret.
UNKEYED_TRUSTED_DEVICE_ENV: Final = "unkeyed_trusted_device"


@configure
@when(OWN_SERVICES_ENV)
def with_the_applications_own_services() -> TwoFactorConfig:
    """Name the application's own classes, and make recency the second factor's."""
    return TwoFactorConfig(
        ip_whitelist_provider=OfficeNetworks,
        two_factor_condition=SkipsGrace,
        two_factor_provider_decider=LastProviderFirst,
        two_factor_token_factory=MarkedTokenFactory,
        recency_requires_second_factor=True,
        second_factor_methods=(AuthenticationMethod.ONE_TIME_PASSWORD, AuthenticationMethod.SMS),
    )


@configure
@when(ALLOW_LIST_ENV)
def with_an_allow_list() -> TwoFactorConfig:
    """Name an allow list, and follow a password alone with a second step."""
    return TwoFactorConfig(ip_whitelist=ALLOW_LIST, security_tokens=(UsernamePasswordToken,))


@configure
@when(RUN_TOGETHER_ALLOW_LIST_ENV)
def with_networks_run_together() -> TwoFactorConfig:
    """Name two networks in one entry, as an environment variable tends to hold them."""
    return TwoFactorConfig(ip_whitelist=("10.0.0.0/8, 192.168.0.0/16",))


@configure
@when(ALLOW_LIST_FROM_THE_ENVIRONMENT_ENV)
def with_an_allow_list_from_the_environment() -> TwoFactorConfig:
    """Read the allow list's one entry from the environment."""
    return TwoFactorConfig(ip_whitelist=(env(ALLOW_LIST_VARIABLE),))


@configure
@when(TRANSLATED_ENV)
def translated_in_memory() -> TranslationConfig:
    """Keep each locale's catalogue in memory: a test writes no cache."""
    return TranslationConfig(cache_dir=None)


@configure
@when(ENCRYPTED_ENV)
def with_encryption_keys() -> TwoFactorConfig:
    """Offer an authenticator app, its secrets encrypted under the key the environment holds."""
    return TwoFactorConfig(
        totp=TotpConfig(enabled=True),
        persistence=InMemoryPersistenceConfig(),
        encryption_keys=(env(ENCRYPTION_KEY_VARIABLE),),
    )


@configure
@when(TOTP_ENV)
def with_an_authenticator_app() -> TwoFactorConfig:
    """Offer an authenticator app with eight-digit codes, naming no key to encrypt with."""
    return TwoFactorConfig(
        totp=TotpConfig(enabled=True, issuer=ISSUER, digits=8, leeway_steps=2),
        persistence=InMemoryPersistenceConfig(),
    )


@configure
@when(BACKUP_CODES_ENV)
def with_backup_codes() -> TwoFactorConfig:
    """Offer backup codes, sets of :data:`BACKUP_CODE_COUNT`."""
    return TwoFactorConfig(
        backup_codes=BackupCodesConfig(enabled=True, count=BACKUP_CODE_COUNT),
        persistence=InMemoryPersistenceConfig(),
    )


@configure
@when(TRUSTED_DEVICE_ENV)
def with_trusted_browsers() -> TwoFactorConfig:
    """Let users trust a browser, under the secret the environment holds, beside both factors."""
    return TwoFactorConfig(
        totp=TotpConfig(enabled=True),
        backup_codes=BackupCodesConfig(enabled=True),
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret=env(TRUSTED_DEVICE_SECRET_VARIABLE),
            lifetime=3600,
        ),
        persistence=InMemoryPersistenceConfig(),
    )


@configure
@when(UNKEYED_TRUSTED_DEVICE_ENV)
def with_trusted_browsers_and_no_secret() -> TwoFactorConfig:
    """Let users trust a browser, naming no secret to hash its validators with."""
    return TwoFactorConfig(
        trusted_device=TrustedDeviceConfig(enabled=True),
        persistence=InMemoryPersistenceConfig(),
    )

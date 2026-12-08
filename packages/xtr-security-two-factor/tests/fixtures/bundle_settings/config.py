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
from xtr_security_two_factor.bundle import TwoFactorConfig

__all__ = [
    "ALLOW_LIST",
    "ALLOW_LIST_ENV",
    "ENCRYPTED_ENV",
    "ENCRYPTION_KEY_VARIABLE",
    "OWN_SERVICES_ENV",
    "TRANSLATED_ENV",
    "translated_in_memory",
    "with_an_allow_list",
    "with_encryption_keys",
    "with_the_applications_own_services",
]

#: The environment naming the application's own class for every setting that takes one.
OWN_SERVICES_ENV: Final = "own_services"

#: The environment naming an allow list, and the one kind of token a step follows.
ALLOW_LIST_ENV: Final = "allow_list"

#: The networks the allow list names.
ALLOW_LIST: Final = ("10.0.0.0/8",)

#: The environment the translation bundle is listed in.
TRANSLATED_ENV: Final = "translated"

#: The environment the secrets are encrypted in, under a key read from the environment.
ENCRYPTED_ENV: Final = "encrypted"

#: The variable the encryption key is read from.
ENCRYPTION_KEY_VARIABLE: Final = "TWO_FACTOR_ENCRYPTION_KEY"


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
@when(TRANSLATED_ENV)
def translated_in_memory() -> TranslationConfig:
    """Keep each locale's catalogue in memory: a test writes no cache."""
    return TranslationConfig(cache_dir=None)


@configure
@when(ENCRYPTED_ENV)
def with_encryption_keys() -> TwoFactorConfig:
    """Encrypt the secrets under the key the environment holds."""
    return TwoFactorConfig(encryption_keys=(env(ENCRYPTION_KEY_VARIABLE),))

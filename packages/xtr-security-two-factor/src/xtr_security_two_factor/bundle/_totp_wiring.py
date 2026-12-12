"""Registering codes from an authenticator app, when the deployment offers them.

Nothing here is registered unless ``totp.enabled``: the provider ``totp``, the
enrolment service, the authenticator checking codes, and the encrypter of the
secrets an enrolment stores — the one service of the package needing
``encryption_keys``, which it refuses without, naming the setting, the first
time it is asked for. The enrolments' repository is the persistence's.

Every factory here states its annotations as objects: the container reads them
to fill each parameter. The clock is asked for by its type: the clock bundle is
one this bundle brings along, so the application's clock is always there.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_clock import ClockInterface
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from xtr_security_two_factor.decorator.as_two_factor_provider import TWO_FACTOR_PROVIDER_TAG
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.encryption.secret_encrypter_interface import (
    SecretEncrypterInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_authenticator_interface import TotpAuthenticatorInterface
from xtr_security_two_factor.totp.totp_authenticator_two_factor_provider import (
    TotpAuthenticatorTwoFactorProvider,
)
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_totp"]


def register_totp(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register the authenticator-app factor, when ``config`` switches it on."""
    if not config.totp.enabled:
        return
    _ = services.set(_secret_encrypter(config))
    services.alias(SecretEncrypterInterface, AesGcmSecretEncrypter)
    _ = services.set(_totp_authenticator(config))
    services.alias(TotpAuthenticatorInterface, TotpAuthenticator)
    _ = services.set(_totp_enrollment(config))
    # A singleton, as every provider is: the registry holding it is one.
    _ = services.set(_totp_provider).add_tag(
        TWO_FACTOR_PROVIDER_TAG,
        alias=TotpAuthenticatorTwoFactorProvider.ALIAS,
        method=AuthenticationMethod.ONE_TIME_PASSWORD,
    )


def _secret_encrypter(config: TwoFactorConfig) -> Callable[[], AesGcmSecretEncrypter]:
    """Return the factory of the encrypter of the secrets stored, over the configured keys.

    The keys travel as the deployment wrote them, placeholders and all: the
    container reads the environment they stand for when it calls this.
    """
    encryption_keys = config.encryption_keys

    def two_factor_secret_encrypter() -> AesGcmSecretEncrypter:
        return AesGcmSecretEncrypter(encryption_keys)

    two_factor_secret_encrypter.__annotations__ = {"return": AesGcmSecretEncrypter}
    return two_factor_secret_encrypter


def _totp_authenticator(config: TwoFactorConfig) -> Callable[..., TotpAuthenticator]:
    """Return the factory of the authenticator checking codes, on the application's clock."""
    leeway_steps = config.totp.leeway_steps

    def two_factor_totp_authenticator(clock: ClockInterface) -> TotpAuthenticator:
        return TotpAuthenticator(leeway_steps, clock)

    two_factor_totp_authenticator.__annotations__ = {
        "clock": ClockInterface,
        "return": TotpAuthenticator,
    }
    return two_factor_totp_authenticator


def _totp_enrollment(config: TwoFactorConfig) -> Callable[..., TotpEnrollment]:
    """Return the factory of the enrolment service, enrolling codes of the configured shape."""
    totp = config.totp
    credential_class = config.totp_credential.classname

    def two_factor_totp_enrollment(
        totp_credential_repository: TotpCredentialRepositoryInterface,
        secret_encrypter: SecretEncrypterInterface,
        totp_authenticator: TotpAuthenticatorInterface,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
    ) -> TotpEnrollment:
        return TotpEnrollment(
            totp_credential_repository,
            secret_encrypter,
            totp_authenticator,
            event_dispatcher,
            issuer=totp.issuer,
            server_name=totp.server_name,
            algorithm=totp.algorithm,
            digits=totp.digits,
            period=totp.period,
            credential_class=credential_class,
            clock=clock,
        )

    two_factor_totp_enrollment.__annotations__ = {
        "totp_credential_repository": TotpCredentialRepositoryInterface,
        "secret_encrypter": SecretEncrypterInterface,
        "totp_authenticator": TotpAuthenticatorInterface,
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": TotpEnrollment,
    }
    return two_factor_totp_enrollment


def _totp_provider(
    totp_credential_repository: TotpCredentialRepositoryInterface,
    secret_encrypter: SecretEncrypterInterface,
    totp_authenticator: TotpAuthenticatorInterface,
    clock: ClockInterface,
) -> TotpAuthenticatorTwoFactorProvider:
    """Build the provider ``totp``, recording a spent code's instant on the application's clock."""
    return TotpAuthenticatorTwoFactorProvider(
        totp_credential_repository,
        secret_encrypter,
        totp_authenticator,
        clock,
    )


_totp_provider.__annotations__ = {
    "totp_credential_repository": TotpCredentialRepositoryInterface,
    "secret_encrypter": SecretEncrypterInterface,
    "totp_authenticator": TotpAuthenticatorInterface,
    "clock": ClockInterface,
    "return": TotpAuthenticatorTwoFactorProvider,
}

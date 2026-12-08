"""Registering codes from an authenticator app, when the deployment offers them."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.exception import ServiceNotFoundError, ServiceResolutionError

from tests.fixtures.bundle_settings.config import (
    ENCRYPTED_ENV,
    ENCRYPTION_KEY_VARIABLE,
    TOTP_ENV,
)
from tests.support.encryption import KEY
from tests.support.sign_in import a_user
from xtr_security_two_factor import (
    AesGcmSecretEncrypter,
    SecretEncrypterInterface,
    TotpAuthenticator,
    TotpAuthenticatorInterface,
    TotpAuthenticatorTwoFactorProvider,
    TotpEnrollment,
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.exception import InvalidConfigurationError

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.bundle_settings"


def _kernel(env: str, environ: dict[str, str] | None = None) -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``."""
    return Kernel(
        _FIXTURE,
        env=env,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}},
        environ=environ,
    )


@pytest.mark.parametrize(
    "service",
    [TotpAuthenticatorInterface, TotpEnrollment, SecretEncrypterInterface],
)
async def test_an_application_offering_no_authenticator_app_registers_none_of_it(
    service: type[object],
) -> None:
    async with await _kernel("test").boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(service)


async def test_an_application_offering_no_authenticator_app_has_no_totp_provider() -> None:
    async with await _kernel("test").boot() as booted:
        registry = await booted.container.get(TwoFactorProviderRegistry)

    assert "totp" not in registry.get_all_providers()


async def test_an_application_offering_an_authenticator_app_has_the_totp_provider() -> None:
    async with await _kernel(ENCRYPTED_ENV, {ENCRYPTION_KEY_VARIABLE: KEY}).boot() as booted:
        registry = await booted.container.get(TwoFactorProviderRegistry)

    assert isinstance(registry.get_provider("totp"), TotpAuthenticatorTwoFactorProvider)


async def test_the_provider_is_built_once() -> None:
    async with await _kernel(ENCRYPTED_ENV, {ENCRYPTION_KEY_VARIABLE: KEY}).boot() as booted:
        first = await booted.container.get(TwoFactorProviderRegistry)
        again = await booted.container.get(TwoFactorProviderRegistry)

    assert first.get_provider("totp") is again.get_provider("totp")


async def test_with_no_encryption_key_the_providers_are_refused_naming_the_setting() -> None:
    async with await _kernel(TOTP_ENV).boot() as booted:
        with pytest.raises(ServiceResolutionError, match='"encryption_keys" is not configured'):
            _ = await booted.container.get(TwoFactorProviderRegistry)


async def test_the_authenticator_checks_codes_on_the_configured_leeway() -> None:
    async with await _kernel(TOTP_ENV).boot() as booted:
        authenticator = await booted.container.get(TotpAuthenticatorInterface)

    assert isinstance(authenticator, TotpAuthenticator)
    assert repr(authenticator) == "TotpAuthenticator(leeway_steps=2)"


async def test_with_no_encryption_key_beginning_an_enrolment_names_the_setting() -> None:
    async with await _kernel(TOTP_ENV).boot() as booted:
        with pytest.raises(ServiceResolutionError) as reported:
            _ = await booted.container.get(TotpEnrollment)

    cause = reported.value.__cause__
    assert isinstance(cause, InvalidConfigurationError)
    assert '"encryption_keys" is not configured' in str(cause)


async def test_an_enrolment_is_begun_in_the_configured_shape() -> None:
    environ = {ENCRYPTION_KEY_VARIABLE: KEY}
    async with await _kernel(ENCRYPTED_ENV, environ).boot() as booted:
        enrollment = await booted.container.get(TotpEnrollment)
        state = await enrollment.begin(a_user())

    assert state.provisioning_uri.startswith("otpauth://totp/ada?secret=")


async def test_the_secrets_are_encrypted_under_the_key_the_environment_holds() -> None:
    environ = {ENCRYPTION_KEY_VARIABLE: KEY}
    async with await _kernel(ENCRYPTED_ENV, environ).boot() as booted:
        encrypter = await booted.container.get(SecretEncrypterInterface)

    written = AesGcmSecretEncrypter([KEY]).encrypt(b"sealed")
    assert isinstance(encrypter, AesGcmSecretEncrypter)
    assert encrypter.decrypt(written) == b"sealed"
